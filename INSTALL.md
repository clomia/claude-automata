# Installing claude-automata

You are the agent of the repository adopting claude-automata, an autonomous
agent environment where transactions are the only write gate into git-tracked
memory. This document defines the **installed state**, not the procedure. The
path there is yours to derive: it depends on this repository, and you are the
one who can see it.

An update converges on the same state. When a session start says the
installation is behind, or the plugins stopped loading after the marketplace
changed, this is the document you re-read: lines that already hold stay as
they are. That is for a repository that adopted claude-automata — its own
settings enable the plugins. Where they reach a session from the machine's
scope alone, an update is not the moment a repository adopts them:
`uvx claude-automata@latest update` brings the machine's plugins and tools up
to date and leaves the repository as it is. Like init, it records what the
machine converged to. A checkout whose settings already hold everything init
writes — a fresh clone or a worktree of a repository that converged through
its own pull request — then starts with its plugins and without a notice,
with nothing run in it by hand; a machine nobody attends needs `update` alone.

## Installed state

When every line below holds, claude-automata is installed.

- `uvx claude-automata@latest init` has converged, with `uv` on PATH for it
  to run at all: every line it prints reports a satisfied state, and `gh` is
  authenticated. `@latest` is part of the command — a bare `claude-automata`
  reuses whatever version uvx cached on this machine, and stale caches are
  real (an unrelated prototype once occupied this PyPI name). Init's first
  line is its own version: output that doesn't start with a version line is
  the stale cache talking, not init. Its output is the oracle for
  prerequisites, so act on its notes instead of re-deriving them. Init also
  brings the plugins up, through the claude CLI — resolved from PATH or its
  standard install location: it updates every install of them on this
  machine to the published versions and installs what this repository
  lacks. A plugin the marketplace stopped publishing is switched off by
  Claude Code itself once the catalog is refreshed; its name leaves the
  settings without anyone's edit.
  The update is machine-wide because the marketplace catalog is: once
  refreshed, an install left behind can stop loading. A Claude Code older
  than the plugins run on is reported first, and the plugins are then left
  as they are until it is updated. When claude cannot be found at all the
  plugins line reads `deferred`, init writes only the settings declaration,
  and the cache converges once you put claude on PATH and re-run init.
- The plugins this repository runs are the versions the marketplace
  publishes and none fails to load: a session start carries no
  claude-automata notice. Init brings them there. Other repositories on this
  machine have their plugins updated by the same run and converge the rest
  themselves — settings, seed and specs are each repository's, and its own
  session start says so.
- The repository's `.claude/settings.json` carries the environment this
  autonomy needs: `model` is `"opus[1m]"`, `autoCompactEnabled` `true`,
  `autoCompactWindow` `1000000`, `autoMemoryEnabled` `false`, and the
  `clomia/claude-automata` marketplace is registered with its plugins
  enabled. One `SessionStart` hook beside the repository's own installs the
  plugins this file turns on in a checkout that lacks them: Claude Code does
  not install what a repository's settings enable, and a fresh clone would
  otherwise work without them, the tx gate included. The hook updates
  nothing, writes neither the repository nor the user's settings, and does
  nothing in CI or a cloud session. It sets no permission mode: Claude
  Code takes `bypassPermissions` only from the command line or user
  settings, never from a repository's.
  The autonomous runs (ploop loops, refine workflows) are unattended — they
  start only in a session the operator opened in that mode
  (`claude --permission-mode bypassPermissions`), and from then on deny by
  themselves every approval a human would otherwise be asked for. That is
  what adopting this environment means. Init writes these values, and a
  cautious human reads them here before delegating the install.
- The session has restarted since init ran: Claude Code reads the new `model`
  only at startup. You can neither restart yourself nor carry this context
  across the restart, so tell the user to restart Claude Code and then
  re-send the same install request. The returning session re-reads this
  document, finds init already converged, and runs the transaction below. If
  the tx skills are missing after the restart, init's plugins line says which
  case you are in: if it read `deferred`, claude was never found and nothing
  was installed — put claude on PATH and re-run init, then restart; if it
  reported them installed, run `/reload-plugins` once to re-register them
  for the session and re-check.
- The GitHub default branch is the branch this repository actually
  integrates into, the one transactions open from and merge back into.
- In that restarted session, one transaction (opened with `/tx:open`, closed
  with `/tx:close`) has carried the adoption to the base branch: the seed's
  artifacts (openspec scaffold, memory-check CI) merged through the
  transaction's own gate with green checks. Branch protection is the seed's
  server-side, best-effort companion: where GitHub offers rulesets to this
  repository it lands and later converges upward; where GitHub withholds
  them (a private repository on a free plan) the seed reports `unsupported`,
  and that line is satisfied as-is — never a reason to change the
  repository's visibility or plan. In the merged state:
  - No tracked living document resolves a gitignored, untracked, or
    system-temp path. The facts those references carried survive, now
    pointed at the tracked source that defines each path (a config key, an
    env var name) instead of the path literal.
  - `openspec validate --strict` under the plugin's pinned version passes
    for whatever specs this repository keeps. Where an update moved the
    validator's rules, specs written under the old ones take the new shape
    with their meaning intact: statements and scenarios are redistributed,
    none rewritten or dropped. The validator's own messages say what shape it
    asks for. That reshaping is one transaction of its own, ahead of other
    work — every later pull request is checked by the same rules.
  - Exactly one CI job reports the `openspec-validate` context. If this
    repository already validated openspec on its own, that job is gone and
    the seeded memory-check workflow carries the context name onward, so
    configurations that required it keep their continuity.
- Pre-existing frozen history under `openspec/changes/archive/` is
  byte-identical to before the adoption, in place. It is judged only as
  pull requests bring files into it, and editing or moving it revokes that
  exemption.
- The host harness (CLAUDE.md, rules, hooks, CI, documentation conventions)
  is intact except where the lines above required otherwise. claude-automata
  binds writes going forward; nothing is restructured retroactively.
- Every decision that belongs to this repository was made by its user, not
  silently by you: the integration branch; the fate of pre-existing specs
  (keep and repair, or delete, but history is never transcribed into new
  specs); whether human review requirements coexist with agent self-merge
  (all rulesets apply together, and the most restrictive wins); which of the
  repository's costly CI jobs carry the tx gate. A job that carries it runs
  once when a series of transactions lands, on the series' top pull request,
  and not at all for a change whose agent judged the job adds nothing to its
  correctness; a job without it runs on every pull request, drafts included.
  The gate and its wiring are the tx plugin's
  [`references/ci-gate.md`](https://github.com/clomia/claude-automata/blob/main/plugins/tx/references/ci-gate.md),
  and the workflows carry what the user chose.
- After the adoption merged: open PRs from before it are rebased so the new
  checks can report, and — where the protection landed — a later `/tx:open`
  has reported it upgraded with required checks. Steady state: every seed
  line reads `present`, or `unsupported` where that is the protection
  line's settled report.

Oracles outrank assumptions, including any this document leaves you with.
Init's output, the seed's one-line reports, `openspec validate`, and CI are
the state of record.
