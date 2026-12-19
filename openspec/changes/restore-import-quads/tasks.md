# Tasks

## 1. Establish pairing evidence

- [ ] 1.1 Compare legacy FCA triangle ordering with known authored quads and intentional triangle pairs exported through both mesh paths. Document collisions and limits on exact recovery.
- [ ] 1.2 Add tests for convex pairs, competing diagonals, nonmanifold edges, UV seams, material changes and sharp normals.

## 2. Restore and verify

- [ ] 2.1 Add the default-off import control, caution text and conservative post-import pairing for each LOD and break piece.
- [ ] 2.2 Retain source correspondence and invalidate stale pairs after edits. Test unchanged ordered triangle replay and edited triangulation.
- [ ] 2.3 Check Blender import with smoothing on and off, verify MOD Viewer output on a representative sample and document limits.
