"""Plant what tx needs in a repository: the openspec scaffold, the CI workflow, the
branch protection. Each step converges and reports one line.

The workflow is the seed's own and is written whole. The protection is an attempt: it
is only ever raised, and its required checks join once they can report."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from src.openspec import NPX_MISSING, PIN
from src.repo import base_branch, git

WORKFLOW_TARGET = Path(".github/workflows/memory-check.yml")
RULESET_NAME = "tx-base-protection"
CHECKS_RULE = "required_status_checks"

RULESET = {
    "name": RULESET_NAME,
    "target": "branch",
    "enforcement": "active",
    "bypass_actors": [],
    "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
    "rules": [
        {
            "type": "pull_request",
            "parameters": {
                "required_approving_review_count": 0,
                "dismiss_stale_reviews_on_push": False,
                "require_code_owner_review": False,
                "require_last_push_approval": False,
                "required_review_thread_resolution": False,
            },
        },
        {"type": "non_fast_forward"},
        {"type": "deletion"},
        {
            "type": CHECKS_RULE,
            "parameters": {
                # strict up-to-date closes the post-rebase-scan race server-side by
                # forcing a re-rebase (and so a re-scan); close rebases anyway.
                "strict_required_status_checks_policy": True,
                "required_status_checks": [
                    {"context": "openspec-validate"},
                    {"context": "docs-form-check"},
                ],
            },
        },
    ],
}


def seed_scaffold() -> None:
    # A store-pointer root (config.yaml `store:`) also counts as present: tx assumes a
    # repo-local openspec root — store-externalized repos are out of scope (loud-fail).
    if Path("openspec/config.yaml").exists():
        print("scaffold present")
        return
    try:
        result = subprocess.run(
            ["npx", "--yes", f"@fission-ai/openspec@{PIN}", "init", "--tools", "none"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        print(NPX_MISSING, file=sys.stderr)
        raise SystemExit(1)
    if result.returncode != 0:
        print(f"openspec init failed (exit {result.returncode})", file=sys.stderr)
        sys.stderr.write(result.stderr or result.stdout)
        raise SystemExit(1)
    print("seeded openspec scaffold")


def workflow_source() -> Path:
    return Path(__file__).resolve().parents[1] / "references" / "memory-check.yml"


def seed_workflow() -> None:
    source = workflow_source()
    if not WORKFLOW_TARGET.exists():
        WORKFLOW_TARGET.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, WORKFLOW_TARGET)
        print("seeded memory-check workflow")
        return
    if WORKFLOW_TARGET.read_bytes() != source.read_bytes():
        shutil.copyfile(source, WORKFLOW_TARGET)
        print("refreshed memory-check workflow")
        return
    print("workflow present")


def run_gh(args: list[str], payload: str | None = None) -> tuple[str | None, str]:
    """(stdout, "") or (None, a one-line reason)."""
    try:
        result = subprocess.run(
            ["gh", *args], input=payload, capture_output=True, text=True, check=False
        )
    except OSError:
        return None, "gh not found"
    if result.returncode != 0:
        stderr_lines = result.stderr.strip().splitlines()
        return None, stderr_lines[
            0
        ] if stderr_lines else f"gh exited {result.returncode}"
    return result.stdout, ""


def failure_report(reason: str) -> str:
    """GitHub withholding rulesets from a plan is a settled state, not a failure."""
    if "Upgrade to GitHub Pro" in reason:
        return "branch protection: unsupported (private repo on a free plan)"
    return f"branch protection: unavailable ({reason})"


def actions_enabled(slug: str) -> bool | None:
    out, _ = run_gh(["api", f"repos/{slug}/actions/permissions", "--jq", ".enabled"])
    return None if out is None else out.strip() == "true"


def workflow_on_base() -> bool | None:
    base = base_branch()
    if base is None:
        return None
    return (
        git("cat-file", "-e", f"origin/{base}:{WORKFLOW_TARGET.as_posix()}") is not None
    )


def reduced(ruleset: dict) -> dict:
    return {
        **ruleset,
        "rules": [r for r in ruleset["rules"] if r["type"] != CHECKS_RULE],
    }


def desired_shape(slug: str) -> tuple[dict, str]:
    if workflow_on_base() is False:
        return reduced(RULESET), "checks rule deferred — workflow not on base yet"
    if actions_enabled(slug) is False:
        return reduced(RULESET), "checks rule skipped — Actions disabled"
    return RULESET, ""


def protection_report() -> str:
    slug, reason = run_gh(
        ["repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"]
    )
    if slug is None:
        return failure_report(reason)
    slug = slug.strip()
    found, reason = run_gh(
        [
            "api",
            f"repos/{slug}/rulesets",
            "--jq",
            f'.[] | select(.name == "{RULESET_NAME}") | .id',
        ]
    )
    if found is None:
        return failure_report(reason)
    if not found.strip():
        shape, note = desired_shape(slug)
        created, reason = run_gh(
            ["api", f"repos/{slug}/rulesets", "--method", "POST", "--input", "-"],
            payload=json.dumps(shape),
        )
        if created is None:
            return failure_report(reason)
        return (
            f"branch protection: attempted ({note})"
            if note
            else "branch protection: attempted"
        )
    ruleset_id = found.strip().splitlines()[0]
    rule_types, reason = run_gh(
        ["api", f"repos/{slug}/rulesets/{ruleset_id}", "--jq", "[.rules[].type]"]
    )
    if rule_types is None:
        return failure_report(reason)
    if CHECKS_RULE in rule_types:
        return "branch protection: present"
    shape, note = desired_shape(slug)
    if note:
        return f"branch protection: present ({note})"
    upgraded, reason = run_gh(
        [
            "api",
            f"repos/{slug}/rulesets/{ruleset_id}",
            "--method",
            "PUT",
            "--input",
            "-",
        ],
        payload=json.dumps(shape),
    )
    if upgraded is None:
        return failure_report(reason)
    return "branch protection: upgraded (required checks added)"


def gate_report() -> str | None:
    """A workflow that skips drafts but does not run when one is marked ready would let
    a stack land unchecked."""
    broken = [
        path.name
        for path in sorted(Path(".github/workflows").glob("*.y*ml"))
        if "tx-light" in (text := path.read_text(errors="replace"))
        and "ready_for_review" not in text
    ]
    if not broken:
        return None
    return (
        f"ci gate: {', '.join(broken)} gates on tx-light but does not run on"
        " ready_for_review — its gated jobs would never run"
    )


def repo_root() -> Path:
    out = git("rev-parse", "--show-toplevel")
    if out is None:
        print("seed requires a git repository.", file=sys.stderr)
        raise SystemExit(1)
    return Path(out)


def main() -> None:
    os.chdir(repo_root())
    seed_scaffold()
    seed_workflow()
    print(protection_report())
    if report := gate_report():
        print(report)


if __name__ == "__main__":
    main()
