## Context
The importer records image hashes for Full. Menus and export currently assume pack support.

## Goals / Non-Goals
Support one installed edition at a time. Preserve the shared module ID, OP defaults, editing metadata and existing Full workflows. No additional game support.

## Decisions
Package an explicit edition flag to prevent leftover files from enabling features in Standard. Default source checkouts to Full. Exclude both pack modules from Standard and guard imports, hashing, registration and controls. Label Full-only documentation. Install each ZIP into a disposable profile and exercise MOD round trips.

## Risks / Trade-offs
Switching editions requires removing the previous installation and restarting Blender to avoid cached modules. Preserve user preferences on ordinary updates. Third-party pack dependencies remain outside Standard.
