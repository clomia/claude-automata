## ADDED Requirements

### Requirement: The marketplace names what it stopped publishing

The marketplace manifest SHALL record, in its `renames` map, every plugin name it stopped publishing — mapped
to `null`, or to the name that replaced it only where an install under the new name needs nothing more. Claude
Code then drops that name from every settings scope and switches the old install off when a machine's catalog
is refreshed, so a retired plugin stops failing at load without a convergence. The manifest SHALL NOT set
`forceRemoveDeletedPlugins`.

#### Scenario: A plugin renamed away

- **WHEN** a machine that still has the old name installed and enabled refreshes its catalog
- **THEN** the old name is gone from its user and project settings and the old install is disabled without a load error

#### Scenario: The dependents follow

- **WHEN** a plugin that depended on the old name is updated
- **THEN** its new dependency is installed with it

#### Scenario: A name leaves the published list

- **WHEN** a plugin is removed from the manifest's `plugins`
- **THEN** the same change adds it to `renames`
