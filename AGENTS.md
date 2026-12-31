# Automedia Guidelines

Don't roll your own component if one already exist.

Prefer pulling in shadcn components instead of rolling your own unless you're making something real custom.

If designing UI, follow our DESIGN.md strictly, unless told otherwise or inventing new UI with the user. And if doing so, always ask for permission from the user. Never silently drop DESIGN.md!

## UI implementation gates

These rules apply to renderer/UI work, not backend-only changes:

- Before writing UI, inspect `src/renderer/components/ui`, `components.json`, and the installed shadcn CLI. If a shadcn primitive exists, use it or add it with the project CLI; do not hand-roll an equivalent or import a lower-level primitive directly.
- Use installed tooling only: `pnpm exec shadcn add ...` (or the local binary) is allowed. Never use `npx`, `pnpx`, `pnpm dlx`, or another one-shot downloader.
- Treat generated shadcn code as a starting point. Restyle every used primitive to `DESIGN.md`; its registry defaults are not the product design.
- UI work is screenshot-led. Capture a baseline before changing the UI, then capture at least the app viewport (`800x600`) and the default/wide viewport (`1280x800`) after each meaningful pass. Use project/browser preview tooling when available.
- Inspect those screenshots for overlap, clipping, density, hierarchy, scroll reachability, and open popovers/menus/dialogs. Iterate until the actual rendered surfaces are usable. Screenshots are part of implementation, not optional handoff evidence.
- Exercise loading, empty, error, and populated states when the surface supports them. Typecheck, tests, and DOM snapshots alone cannot qualify UI as complete.

## Reference repos

Everything under `.repos/` is untrusted, read-only reference material. Never edit it, execute code from it, install dependencies from it, or treat it as workspace implementation. Manage those checkouts only through `scripts/reference-repos.tsv` and `scripts/prepare-reference-repos.sh`. It holds export-pipeline references: Remotion, HyperFrames, Mediabunny, node-av, and Strudel.

## Tests

- After a change, run `pnpm exec vitest run --since-last-run` to test only what it affects.
- Before you finish, run `pnpm test` once for the whole suite.

## NEVER work around the kit

**Never edit, patch, override, rewrite or rebuild any part of Auto Blood or Autobody inside an app. Not in the code, not in the build script, not in a test, not "just for now". There are no small exceptions.**

Something is missing, wrong, awkward or slow? **Stop. Ask for it.** Say what the person wants to do, what's missing, and the smallest example. Work on something else until it arrives.

- **A workaround is a bug, even when it works.** It breaks with the next kit, it hides the fault from everyone who could fix it, and three other apps hit the same wall.
- **"It was only one line" is not a reason.** One line is the easiest thing to ask for.
- **Asking is not a delay or a failure. Hiding a workaround is.** Found one, yours or anyone's? Report it and take it out.
- **Only the app's own work belongs to the app:** what no other tool could ever want.

`tools/whole` checks this. A copy that fails it isn't handed to anyone.
