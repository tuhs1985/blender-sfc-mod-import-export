# Design

## Context

The user chose both workflows on 2026-12-19. The local modernization branch `codex/damage-layout-variants` includes an in-progress reader in `src/rendering/ue/prepared_materials.py` and a contract in `docs/contracts/UE_ENHANCEMENTS.md`. Its FCA pilot maps `assets/models/fca/baydeck.bmp` to `hull.png`. Both file hashes were independently checked. Recheck the development contract before implementation. The offline results do not establish packaged gameplay compatibility.

## Goals / Non-Goals

Support existing and newly authored ships using the same pack writer. Leave generation, load order, activation and damage to the wrapper. Defer normal, metallic, AO, height and packed textures until supported by the reader.

## Decisions

- Offer a separate SFC Modernization Material Pack export and an opt-in pack choice during classic export. Keep the ordinary output mode, LOD and smoothing controls independent.
- Retain original texture identity separately from editable replacement images. Use the verified game-relative path for installed models. For an uninstalled ship, let the artist confirm its intended folder under `assets/models/` and select the final classic files. Resolve actual filenames including extensions. Never derive the source from the HD image or Blender slot number.
- Write `mods/<id>/mod.json` with schema `sfc.ue.material-mod.v1`, a nonempty version string and an overrides array. Each row contains kind, normalized game-relative target, source (original SHA-256), file (pack-relative replacement) and sha256 (replacement SHA-256). Use lowercase hex. Keep image paths within the pack. Assemble only explicitly selected replacement assets, preserving bytes. Allow already staged files.
- Use image for diffuse or illumination replacements. Associate roughness with the original diffuse target even when colour is replaced. The wrapper requires lit roughness enabled. When omitted, leave generation to the wrapper.
- Load packs by explicit choice and restore only verified assignments. Preserve both roles when the same image serves as colour and illumination.

## Risks / Trade-offs

One target can span slots, LODs, pieces and ships. Show affected uses and resolve conflicting replacements before writing. A changed classic image requires refreshed source identity and a rebuilt pack. Keep pack failures separate from ordinary MOD export and avoid publishing a pack for skipped, unverified base files.
