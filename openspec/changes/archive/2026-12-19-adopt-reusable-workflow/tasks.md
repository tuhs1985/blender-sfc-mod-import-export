# Tasks

- [x] Inspect the strategy, Git state, existing project records and available tools.
- [x] Adapt the project instructions and contributor workflow; reconcile stale context without changing application behavior.
- [x] Validate OpenSpec and links, inspect the diff and record actual verification and remaining prerequisites.

## Verification — 2026-11-30

- `openspec validate adopt-reusable-workflow --strict` passed and confirmed `skip_specs` is supported; no product spec was added.
- Checked repository workflow links and the local strategy path, and inspected Git state and the focused diff. The existing Obsidian project note was updated in its Current state section.
- OpenSpec 1.16.1, Python, GitHub CLI, Obsidian CLI and Blender 5.0 were found locally. A Blender executable exists at `C:\Program Files\Blender Foundation\Blender 5.0\blender.exe`; it is not on PATH.
- This is a documentation/process change; application tests and packaged or interactive Blender checks were not rerun. OpenSpec validation is not runtime or user acceptance evidence. The app selects the lead model; this session cannot verify or change it to enforce the documented preference.
