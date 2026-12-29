# principles Specification

## Purpose

One page on how to judge, for work of any kind. This capability says before whom it stands, when, and for whom it does not.

## Requirements

### Requirement: The page stands before whoever judges

Where the plugin is on, its page — the design principles, then what they say where there is no code — SHALL stand whole
in the context of the session and of every agent it hires, from their start and again after a compaction, and once.

#### Scenario: A session and an agent it hires

- **WHEN** a session starts and hires an agent
- **THEN** each has the page ahead of its first request

#### Scenario: After a compaction

- **WHEN** the session's context is compacted
- **THEN** the page stands beside the summary

#### Scenario: A resume

- **WHEN** a session that has the page is resumed
- **THEN** it has the page once

### Requirement: The page comes only where it was asked for

The marketplace SHALL hold the plugin off by default. A repository SHALL turn it on by its own settings, and its
checkouts SHALL then get it as they get the other plugins.

#### Scenario: A repository that did not ask

- **WHEN** a repository adopts claude-automata or updates it
- **THEN** no session or agent there gets the page

#### Scenario: A new clone of one that did

- **WHEN** a session starts in a new clone whose settings hold `principles@claude-automata` at `true`
- **THEN** the plugin is installed there and the value stays
