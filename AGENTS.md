# Automedia guidelines

Automedia is two native programs, written in [Blood](https://blood-lang.org):

- `window/` is the app's window. [`window/README.md`](window/README.md) says how to build and test it.
- `command/` is the engine and the `automedia` command. [`command/README.md`](command/README.md) says the same for them.
- `kit/` holds the parts the window shares with other tools. Nothing in it is ever changed here.
- `src/engine` holds what runs in the pages, the examples and the texts of the MCP tools.

[The reference](docs/reference.md) has the rest of the layout.

## Working on the window

- Buttons, panels, lists, fields, menus and dialogs come from the kit. Look in [`kit/pkg/look`](kit/pkg/look/README.md) first, and ask for what is missing.
- Follow [DESIGN.md](DESIGN.md). To do something it doesn't have, ask the person first.
- Look at pictures of every change, at 1280×800 and at 1000×640. The skill `run-automedia` makes them without a window on anybody's screen.
- Check for overlaps, cut words and things out of reach, also with menus, panels and dialogs open. Try it empty, loading, failing and full.
- Never open a window on the person's screen, never use their library, and make no sound.

## Tests

- After a change to `window/`: `kit/tools/test automedia.window`, and the programs in `window/tests` that the change could break.
- After a change to `command/`: `kit/tools/test automedia`, and the programs in `command/tests` that the change could break.
- After a change to `src/`: `pnpm exec vitest run --since-last-run`, and `pnpm check` and `pnpm test` once before you finish.

## NEVER work around the kit

**Never edit, patch, override, rewrite or rebuild any part of Auto Blood or Autobody inside an app. Not in the code, not in the build script, not in a test, not "just for now". There are no small exceptions.**

Something is missing, wrong, awkward or slow? **Stop. Ask for it.** Say what the person wants to do, what's missing, and the smallest example. Work on something else until it arrives.

- **A workaround is a bug, even when it works.** It breaks with the next kit, it hides the fault from everyone who could fix it, and three other apps hit the same wall.
- **"It was only one line" is not a reason.** One line is the easiest thing to ask for.
- **Asking is not a delay or a failure. Hiding a workaround is.** Found one, yours or anyone's? Report it and take it out.
- **Only the app's own work belongs to the app:** what no other tool could ever want.

`kit/tools/whole` checks this. A copy that fails it isn't handed to anyone.
