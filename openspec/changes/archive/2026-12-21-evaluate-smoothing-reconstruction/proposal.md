# Evaluate smoothing reconstruction

## Why

The weld change preserves source corner normals. A modeler editing a restored ship also needs to see how it shades once Blender rebuilds normals from sharp edges. Max masks, original connectivity and rendered appearance provide different evidence.

## What Changes

- Reconcile the December 21 research, corrected tolerance and Garth findings.
- Compare ordinary import, reconstructed quads, welded quads with retained shading and an experimental reconstruction in four local Blender scenes for Majestic, Siren and WZ FCA.
- Test selected sharp flags independently in a fifth scene in a separate local file. Record the modeler's decision before proposing any importer behavior.

## Capabilities

### New Capabilities

### Modified Capabilities

## Impact

Research and local review assets only. No add-on, UI, export or release changes. Keep fixtures and generated Blender files outside Git. The existing weld and deferred MOD Viewer changes remain separate.
