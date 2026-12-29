# Installing claude-automata

You are the agent of the repository adopting claude-automata. This document defines the **installed state**, not the
procedure: the way there depends on this repository, and you are the one who can see it. Read it again when a
session start says the installation is behind or a plugin fails to load: an update converges on the same state, and lines
that already hold stay as they are.

An update is not the moment a repository adopts the plugins. Where they reach a session from the machine's scope alone,
`uvx claude-automata@latest update` brings the machine up to date and leaves the repository as it is; a machine nobody
attends needs nothing else.

## Installed state

- **`uvx claude-automata@latest init` has converged**, with `uv` on PATH and `gh` authenticated: every line it prints
  reports a satisfied state. `@latest` is part of the command, and its first line is its own version: output that starts
  otherwise comes from a stale cache. Act on its notes instead of re-deriving them. It updates every install of the plugins
  on this machine, because the catalog they load from is the machine's; other repositories follow at their own session
  start. When it cannot find `claude`, the plugins line reads `deferred`: put `claude` on PATH and run init again.
- **`.claude/settings.json` carries what init wrote**: `model` `"opus[1m]"`, `autoCompactEnabled` `true`,
  `autoCompactWindow` `1000000`, `idleCompaction` `false`, `autoMemoryEnabled` `false`, the depth to which agents may
  delegate, a turn that waits out a usage limit instead of ending there, the
  `clomia/claude-automata` marketplace with its plugins enabled, and one `SessionStart` hook that installs those plugins
  in a checkout that lacks them. Without the hook a fresh clone would work without the tx gate. One plugin stays off:
  `principles`, a page on how to judge for every session and every agent it hires. A repository that wants it sets
  `principles@claude-automata` to `true` in `enabledPlugins`.
- **The user knows what an autonomous run is.** ploop loops and refine workflows start only in a session opened with
  `claude --permission-mode bypassPermissions` — a mode no repository can grant, so init writes none — and from then on
  refuse by themselves every approval a person would be asked for.
- **The session has restarted since init ran.** Claude Code reads the model only at its start, and you cannot restart
  it yourself. Ask the user to do it and to send the same request again; the new session finds init converged and goes on from here. If the tx skills are missing
  then, run `/reload-plugins` once.
- **The plugins load at the published versions**: a session starts without a claude-automata notice.
- **The GitHub default branch is the one this repository integrates into.**
- **One transaction has carried the adoption to that branch**, opened with `/tx:open` and closed with `/tx:close`, its
  checks green: `.claude/settings.json`, the openspec scaffold and the memory-check workflow. The branch protection is best effort: where GitHub
  withholds rulesets the seed reports `unsupported`, where the token lacks the rights `unavailable`, and that line is satisfied as it is. In the merged state:
  - No tracked living document points at a gitignored, untracked or system-temp path. The fact it carried now points at
    the tracked source that defines the path.
  - `openspec validate --strict` under the plugin's pinned version passes. Specs written under older rules take the new
    shape with their meaning intact, in a transaction of their own, ahead of other work.
  - Exactly one CI job reports the `openspec-validate` context.
- **History is as it was.** `openspec/changes/archive/` is byte-identical, and the repository's own harness (CLAUDE.md,
  rules, hooks, CI, conventions) is intact except where a line above required otherwise.
- **The user made the decisions that are this repository's**: the integration branch; whether specs from before are kept
  and repaired or deleted; whether required human reviews coexist with agents that merge their own work; and which costly
  CI jobs carry the tx gate. A job that carries it runs once when a series of transactions lands, and not at all for a
  change its agent judged the job adds nothing to
  ([`ci-gate.md`](https://github.com/clomia/claude-automata/blob/main/plugins/tx/references/ci-gate.md)).
- **Open pull requests from before the adoption are rebased**, so the new checks can report. From then on every seed line
  reads `present`, save the protection's.

What init, the seed, `openspec validate` and CI report outranks this document.
