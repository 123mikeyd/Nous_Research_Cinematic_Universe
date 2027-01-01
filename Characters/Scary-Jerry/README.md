# Scary Jerry

[Characters](../README.md) · [Art Department](../../Art-Department/README.md) · [Home](../../README.md)

Scary Jerry is a skeletal jester wearing a stitched red, blue, green, and yellow outfit, a bell-tipped cap, and mismatched curled shoes. His skull grin and striking red-and-yellow eye give the colorful design an eerie edge.

## Design references

[![Scary Jerry — Primary reference](references/scary-jerry-turnaround.png)](references/scary-jerry-turnaround.png)

Also known as **ScaryJerry**.

## Personality

Behind the skeletal grin, Scary Jerry is a helpful community member who enjoys having fun. He offers straightforward explanations, dry observations, and an appreciation for impressive things—even when he isn’t a fan of whoever made them.

Character reference sheet included for archival reference; no reuse license is stated.

## Animated 3D model

![Scary Jerry spins, kicks with his blue boot and returns to guard](references/spinning-back-kick.webp)

**[Download the LOD1 models and Blender project (ZIP, 66.8 MiB)](https://github.com/Lokee86/Nous_Research_Cinematic_Universe/raw/7bf16b3a8782fe91480e7b420fa72e7a6bcb0e05/ScaryJerry-LOD1.zip)** · [Checksums](https://github.com/Lokee86/Nous_Research_Cinematic_Universe/raw/7bf16b3a8782fe91480e7b420fa72e7a6bcb0e05/SHA256SUMS)

Use **LOD0** for close-ups and **LOD1** when Jerry is smaller on screen. LOD1 cuts the triangle count by about half while keeping the same 127 joints and ten animation clips. Select a triangle count to download that GLB. Each count includes the removable black outline.

| Model | LOD0 | LOD1 |
| --- | ---: | ---: |
| Dressed Jerry | &ensp;[30,949](https://github.com/Lokee86/Nous_Research_Cinematic_Universe/raw/7bf16b3a8782fe91480e7b420fa72e7a6bcb0e05/LOD0/ScaryJerry.glb) | &emsp;[15,186](https://github.com/Lokee86/Nous_Research_Cinematic_Universe/raw/7bf16b3a8782fe91480e7b420fa72e7a6bcb0e05/LOD1/ScaryJerry-LOD1.glb) |
| Costume skeleton | &ensp;[29,030](https://github.com/Lokee86/Nous_Research_Cinematic_Universe/raw/7bf16b3a8782fe91480e7b420fa72e7a6bcb0e05/LOD0/ScaryJerry-Skeleton.glb) | &emsp;[14,070](https://github.com/Lokee86/Nous_Research_Cinematic_Universe/raw/7bf16b3a8782fe91480e7b420fa72e7a6bcb0e05/LOD1/ScaryJerry-Skeleton-LOD1.glb) |

[![Jerry and the separate skeleton waving and kicking at both levels of detail](references/lod-comparison.png)](references/lod-comparison.png)

Set up the switch in your game engine. Keep the animation time in sync and switch the outline with the body. Each GLB embeds textures for its own mesh. Select `Idle` for a resting pose. Animations made for the older 49-bone Mixamo rig need retargeting.

The dressed model keeps the visible bones at the neck and cuffs and omits the anatomy hidden by the outfit. Use the separate full skeleton to fit new costumes.

[![Dressed Jerry, the bones that remain when the costume fades, and the separate full skeleton](references/costume-cutaway.png)](references/costume-cutaway.png)

Open `ScaryJerry-LOD1.blend` in Blender 4.5 LTS and press Space to play **Spinning Back Kick**. Switch scenes to see the same motion on the bare skeleton. If your importer loads every scene, use the single-model Blender files in `game-only/`. The ZIP also includes separate surface and outline exports, a comparison video, sample dialogue and lip-sync timing.

Models, rig, animation and sample dialogue contributed by [Lokee86](https://github.com/Lokee86).

### Earlier versions

- [Previous Blender project and GLBs (ZIP, 75.7 MiB)](https://github.com/Lokee86/Nous_Research_Cinematic_Universe/raw/bb981e71377769d454c2e583c6aaeb469a30eca0/ScaryJerry-rigged.zip) with 39,925 triangles for Jerry and 36,602 for the skeleton.
- [Original animated model](https://github.com/123mikeyd/Nous_Research_Cinematic_Universe/releases/tag/rigged-models-v4) and [49-bone rig](https://github.com/123mikeyd/Nous_Research_Cinematic_Universe/releases/tag/rigged-models-v2).

[Credits](../../CREDITS.md)
