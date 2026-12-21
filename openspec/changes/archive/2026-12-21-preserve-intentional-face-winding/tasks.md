## 1. Daedalus regression

- [x] 1.1 Verify the source and imported domes with flat and stored shading, restored quads and welding.
- [x] 1.2 Reparse both export modes, check facing and demonstrate detection of a reversed face.
- [x] 1.3 Record the local command and results and validate the change.

## Evidence

From the repository root with Blender 5.3.1, substitute the local path to the original model.

```text
blender -b --factory-startup --python-exit-code 1 --python tests/blender_daedalus.py -- "path/to/Daedalus.MOD"
```

Fixture SHA-256 `D2FFDEAAA484B89A43F9226881DE3865F0AB809B20FD65101E2161466ACC7FC4`. Keep the fixture local.

All eight round trips passed. Flat triangles, stored normals, restored quads with stored normals and the welded restored mesh each passed direct normals and Blender surface splitting. Both domes retained 108 inward triangles per side and their vertex positions. Reversing one source triangle in memory while retaining its normal triggered the winding check. No runtime changes required.
