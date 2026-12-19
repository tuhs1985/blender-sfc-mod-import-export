# Design

## Context

The local FCA study in docs/smoothing-review.md found matching corner directions across ten dish edges. Normalizing 2,285 corners yielded no conclusive difference at the tested scale.

## Goals / Non-Goals

Explain the observed image if possible. Exclude automatic sharp-edge rules, default changes and redistribution of assets.

## Decisions

Hold LOD, viewpoint, textures and lighting fixed. Compare a baseline with isolated changes to normal length, corner direction and face direction. Use a known sharp edge as a control. Verify changed byte ranges before interpreting images.

## Risks / Trade-offs

Face direction may alter culling. Exclude visibility changes from lighting conclusions. If capture conditions cannot be matched, report uncertainty and keep current behavior.
