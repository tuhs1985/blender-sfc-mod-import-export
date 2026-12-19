# Project workflow

This adapts the user's [reusable workflow strategy](<C:/Users/rober/OneDrive/Documents/Obsidian Vault/02 - Projects/Coding Projects/SFC Modernization Project/Reusable Codex Workflow - OpenSpec and Superpowers.md>) to this repository. The source is local to the user's machine; this document and `AGENTS.md` carry the repository guidance.

## One plan and clear records

- OpenSpec owns approved scope, requirements, design decisions and tasks for substantive changes. Read the relevant active change and its evidence before proceeding. Use `skip_specs: true` for process-only changes where supported; do not invent product requirements.
- Use Superpowers to refine that plan and to implement, diagnose, review and verify. Do not create a competing plan under `docs/superpowers`. Existing authorization for the same scope remains valid; ask about consequential new scope or decisions.
- `AGENTS.md` holds standing rules; `README.md` and [user guide](user-guide.md) cover entry points and user workflows; [format research](reverse-engineering.md) and other `docs/` records retain evidence and uncertainty. [Parking lot](parking-lot.md) holds deferred ideas. The existing Obsidian project note is human-facing context; repository code and OpenSpec remain authoritative.
- Record a dated handoff or verification note when work spans sessions or evidence needs it. Link to authoritative records instead of duplicating task lists. Reconcile any handoff against the actual branch, commit and dirty files on resume.

## Working and verification

Use Blender MCP when connected to inspect a live scene, including unsaved edits. Confirm the active scene and objects before editing. For reproducible checks on saved files, use Blender Core and the installed Blender tools to inspect topology, UVs, material nodes and shading. Record the Blender version and whether the evidence came from a live scene or a fresh background import.

Inspect instructions, Git state, relevant entry points, tests and installed tools before changing work. Preserve existing changes and distinguish established facts from hypotheses. Keep approved application scope and user settings intact.

Use the active OpenSpec tasks for substantial changes. Implement coupled work inline, use focused reproductions for bugs, and review an integrated increment independently when warranted and authorized. Verify affected boundaries with meaningful, proportional checks; reuse still-valid evidence. OpenSpec validation checks planning structure, not runtime behavior or user acceptance. Record actual results, unrun checks, assumptions and limits; only complete tasks supported by their required evidence. Update affected operating instructions with the change.

The repository's common checks are `python -m unittest discover -s tests -v`, Blender background execution of `tests/blender_import_smoke.py`, and `openspec validate --all --strict`. Run the subset appropriate to the change; use the Blender executable installed on the machine. Package and interactive or in-game checks are separate forms of evidence. Keep tests, tools, local fixtures and process documentation outside the add-on package unless needed for users.

## Delegation and model profile

The lead owns integration, acceptance, documentation and communication and normally works inline. Spawn helpers only when permitted by active instructions and when a bounded independent outcome justifies the cost. Prefer one helper; additional helpers require distinct outcomes and available capacity. Assign one writer per file, keep shared contracts and coupled work under one owner, and serialize shared builds, installations, devices and other exclusive resources. Helpers do not change scope or stage, commit, push, merge or publish independently.

The user currently selects GPT-6.1 Terra at medium effort for the lead. A bounded helper uses `gpt-6.1-sol` at medium effort. High effort is reserved for a concrete difficult synchronization, identity, native-hook or GPU issue, or risky final review, with a recorded reason. Extra High requires separate user approval. Do not use Astra or 6.2 models, silently substitute unavailable models, or rely on unverified inheritance. Choose helper model and effort explicitly when the active tool and higher-priority instructions allow it. The app controls the lead model; Markdown cannot select or change it. Report unavailability or a session already running outside the preference rather than claiming compliance.

A helper assignment should identify the intended outcome and OpenSpec task, checkout and dirty baseline, focused context, exclusive paths or read-only scope, checks, resources, budget and stop conditions. Require the helper to return changed files, actual evidence and unrun checks, findings, available usage, remaining gaps and cleanup status. The lead resolves findings; compare delegation costs only using real comparable evidence.

## Continuity and boundaries

Use the existing Obsidian vault and project folder; do not create another vault. For an explicitly parked session, keep two substantive restart paragraphs followed by a compact session summary, including Git state, evidence, blockers and next actions. Preserve history.

Attach the existing Fuel Guard as instructed by the active session; never invent a chat ID or start a duplicate daemon. Fuel Guard is advisory under the current project/session policy: an allowance threshold alone does not force a stop, and explicit user direction and actual runtime restrictions control continuation. Drain owned helpers and processes and preserve partial work when stopping. Do not stage, commit, push, merge, publish or delete historical work without authorization.
