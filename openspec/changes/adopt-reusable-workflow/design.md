# Design

## Decisions

- OpenSpec remains authoritative for substantial change scope, design and tasks; Superpowers supplies applicable execution practices without a second task plan.
- `AGENTS.md` contains short standing rules; `docs/workflow.md` provides the record map, practical workflow, delegation and verification details. The existing Obsidian note remains a human-facing pointer, not a second requirements tracker.
- Fix the obsolete orientation instruction in OpenSpec context by pointing to the current user guide, without changing product requirements.
- Keep the model profile as a user preference subject to higher-priority instructions and actual availability. The user currently selects GPT-6.1 Terra medium for the lead; the app controls that selection and repository markdown cannot change it. Use agents only with a clear justification and when authorized.
- Fuel Guard remains advisory as required by the active session policy. A generic threshold in the source strategy cannot override that policy.

## Boundaries and recovery

Do not edit other projects, install tools, stage or publish. Documentation changes are reversible through normal Git review. Preserve all existing active changes and their task status. If a tool or model is unavailable, report it rather than silently substituting.
