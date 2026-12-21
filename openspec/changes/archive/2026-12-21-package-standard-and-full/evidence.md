# 1.0.0 verification

Blender 5.3.1 on Windows, December 21, 2026. Both ZIPs installed in independent temporary profiles. Run `python tests/check_packages.py "path/to/blender"` to repeat the installation, module presence, registration, default preferences, saved cube quad restoration, Full pack and disable checks.

Each installed edition also imported the local original Orion Pirates LCA and LCA break model with quad recovery. After Split Surfaces export, a fresh Blender session restored saved smoothing and quads for both outputs. Saving and reopening the scene and exporting with Blender Normals produced validated companions. The source texture location warning was expected. No game assets are distributed.

The Python suite passed 50 tests. Blender import, quads, editing, smoothing, weld, export modes, Daedalus winding, material packs and preference persistence passed. These checks exercise Blender and file round trips. This release has not been tested in a fresh in-game session.
