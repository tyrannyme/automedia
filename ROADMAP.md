# Roadmap

Follow-ups from the move off FFmpeg to Mediabunny, `modern-gif`, and `wasm-webp`. None of these block exports today.

## Export fidelity

- **Source sample rate.** Audio now always exports at 48 kHz. FFmpeg kept the first source's rate (often 44.1 kHz). This is harmless; keep it unless a user needs the source rate.

## Upstream

- **libvpx in node-av's Windows builds.** It is compiled for AVX-512 without checking the processor, so VP9 crashes on one without it. We encode VP9 in Chromium on Windows instead (`src/engine/chromium-vp9.ts`). Report it, and go back to node-av once a build checks.
- **`modern-gif` cropping.** Its transparent-border crop scans columns with `y < bottom` instead of `y <= bottom`. A frame whose visible content is a single row, or whose bottom content row reaches past the rows above, loses pixels. This is rare in real renders. Report it, or pad around it if it shows up.
- **`wasm-webp` packaging.** The package entry points do not resolve under Node ESM, and `decodeRGBA` returns a view into freed wasm memory. We load the Emscripten factory directly and decode through `decodeAnimation`, in `src/engine/animation.ts` and `src/types/wasm-webp.d.ts`.

## UI

- **Finished export dialog overflow.** At 800×600 the output path overflows the dialog and "Export again" extends past its edge. This predates the Mediabunny migration. Truncate the path and let the actions wrap, following `DESIGN.md`.
