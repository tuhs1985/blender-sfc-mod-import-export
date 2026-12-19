# Design

## Context

Import constructs ordered faces and applies normals by corner. Export uses Blender loop triangles, whose diagonal can differ after joining faces.

## Goals / Non-Goals

Keep reconstruction optional across LODs and break pieces. Exclude welding, guessing across seams and changing the MOD layout.

## Decisions

Run a second pass after ordinary import. Require two incident triangles, four distinct vertices, compatible corner data and a convex, near-planar outline. Use local triangle order and diagonal patterns as supporting evidence only. Reject competing matches. Retain source indices and corner correspondence so unchanged faces can replay their original records. Revalidate after edits.

## Risks / Trade-offs

A plausible pair may be two intentional triangles. Prefer missed pairs to false joins. Test whether our exported ordering uniquely encodes the diagonal with mixed triangle and quad inputs. If ambiguous, document the limit and defer any extra metadata to a separate decision.
