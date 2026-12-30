## ADDED Requirements

### Requirement: What a session runs is what is judged

Where a plugin is installed more than once, the version judged SHALL be the one the session runs: of the installs that
reach it, the first Claude Code lists. An install reaches a session from the user's or the managed scope, or when it was
made in any folder or worktree of the session's repository.

#### Scenario: An install nothing runs

- **WHEN** a session in a subfolder runs the current version from the repository's or the user's install, and an older install of that subfolder is listed after it
- **THEN** the session starts without a notice

#### Scenario: An old install made elsewhere in the repository

- **WHEN** the first listed install that reaches the session was made in another folder or worktree of its repository and is behind
- **THEN** the notice lists the plugin, whatever newer install is listed after it
