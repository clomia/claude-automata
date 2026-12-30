<p align="center">
  <a href="https://claude-automata.clomia.com/"><img src="https://raw.githubusercontent.com/clomia/claude-automata/main/site/assets/banner.png" alt="claude-automata: 24/7 full self-driving for Claude Code" width="840"></a>
</p>

<p align="center"><strong>Your agent stops when it thinks it's done. This one stops when it's actually done.</strong></p>

<p align="center">
  An agent environment for Claude Code, modeled on human memory.<br>
  Hand it months of work and rest: it finishes in days.
</p>

<p align="center"><a href="https://claude-automata.clomia.com/"><strong>See more</strong></a></p>

<p align="center"><sub>This README is the summary. The site walks the whole system, animated.</sub></p>

<p align="center">
  <a href="https://pypi.org/project/claude-automata/"><img src="https://img.shields.io/pypi/v/claude-automata?style=flat&color=f54e00" alt="PyPI"></a>
  <a href="https://github.com/clomia/claude-automata/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/claude-automata?style=flat&color=447e48" alt="License"></a>
</p>

English | [한국어](https://github.com/clomia/claude-automata/blob/main/README.ko.md)

---

Claude Code ends its turn the moment it believes it's finished, and loses the detail at the next compaction. claude-automata rebuilds it around the way human memory works:

| Plugin | Memory role |
|---|---|
| **ploop** | working memory: a single session sails autonomously for days, held to the goal you anchored it to |
| **tx** | consolidation: the screening gate into long-term memory (verify, CI, squash merge) |
| **refine** | re-grounding: large-scale workflows that eliminate technical debt |

Long-term memory is the repository's own git-tracked text, not a database. Recall is grep. Whatever never passes the gate dies with the loop, on purpose.

One more is off until you ask for it: **principles** puts a page on how to judge before the session and every agent it hires.

## Getting started

Open Claude Code in your repository and enter this instruction:

```
Read https://raw.githubusercontent.com/clomia/claude-automata/refs/heads/main/INSTALL.md with curl -sSL and install claude-automata.
```

Your agent reads [INSTALL.md](https://github.com/clomia/claude-automata/blob/main/INSTALL.md) and installs claude-automata. Needs [Claude Code](https://claude.com/claude-code), [uv](https://docs.astral.sh/uv/getting-started/installation/) and a GitHub repository, on POSIX (macOS / Linux / WSL). The install is committed to your repository: clone it on a new machine, and the plugins install themselves when you open a session.

## Operating the loop

```
/ploop:define-mission          # an agent interviews you, interprets your intent, and writes the anchor
claude --permission-mode bypassPermissions "/ploop:launch ANCHOR.md"   # a fresh session, and the loop is on its way
```

When the agent calls the mission done, a hook blocks the stop and sends it back to the anchor.

```
agent › Mission accomplished. Stopping.
hook  › Stop blocked. Re-read your anchor and hold your state against it.
agent › The mobile layout was never measured. …resuming.
```

The loop ends when the agent finds nothing left that the anchor asks for, rests while there is only waiting, and wakes when something arrives. [See it on the site.](https://claude-automata.clomia.com/#done) The anchor survives every auto-compaction, and the loop fully complies with your subscription plan's terms of service.

<details>
<summary><strong>Pause, resume, observe</strong></summary>

<br>

- Keep Auto-Compact on. The loop runs unattended: open its session with `claude --permission-mode bypassPermissions` (it refuses to launch otherwise), and nothing in it waits for a human — every approval it would ask for is declined and the loop moves on.
- `/ploop:launch` takes the anchor itself or the name of the file it lives in, also from the command line: `claude --permission-mode bypassPermissions "/ploop:launch anchor.md"`. Launch it again after an edit and the loop goes on with the new text. For a script: `~/.claude/plugins/data/ploop-claude-automata/<session id>_active` exists while the loop is armed.
- `/ploop:off` pauses the loop. `/ploop:on` resumes or restores it, even after an accidental ESC, an API error, or a session limit (interrupt with ESC first if a turn is running).
- `/ploop:docent` reports the loop's progress. Run it in a **separate session, same directory**: questions go to the docent, and the loop session stays untouched.
- `/ploop:prepare-compact` goes before a manual `/compact`: the agent clears its work environment of what has served its purpose, then brings the loop memory up to date. Ahead of an automatic compaction the loop is told the same on its own.
- `/ploop:rebalance` is the mid-course review of a long loop: the agent reviews the path so far, the path ahead and its strategy from the records, and amends the anchor itself where the direction has moved.

</details>

## Change as transactions

Agents drive tx on their own. Every change lands as one verified, CI-green squash merge behind an integrity boundary, and tx blocks writes to the base branch in between. You review merged results, not work in progress.

## Keep the repository lean

```
/refine:code [focus] · /refine:docs [focus]
```

Repository-wide workflows that clear technical debt: code architecture and doc-to-code alignment. They touch only the representation layer and never change behavior. A run can sweep the whole codebase and take ten hours or more; watch it with `/workflows`. Like the loop, it runs unattended and starts only in a bypassPermissions session.

---

<p align="center"><a href="https://claude-automata.clomia.com/"><strong>See more</strong></a></p>

Apache-2.0 · Recursive self-improvement: claude-automata is developed inside claude-automata. A Claude Code agent running this environment authored every contribution in this repository.
