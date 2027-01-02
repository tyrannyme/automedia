---
name: run-automedia
description: Build, start and use Automedia's window without a screen. Use when asked to launch or run the app, take a picture of its window, click through it, open or play a composition, test an export, or confirm a change to the window in the real app.
---

Automedia's window is a native program in `window/`. `kit/tools/hidden` gives it
a screen nobody sees, and a script uses it as a person does. Run everything from
the root of the repository.

Never open the window on the person's screen, and never point it at their
library. `window/start` refuses a real screen and brings a library of its own.

## Build

```bash
window/build-engine      # out/native/automedia
window/build --dev       # out/native/automedia-window
```

[`command/README.md`](../../../command/README.md) says what has to be in
`out/native` before the first build. The hidden screen needs Linux with KDE's
KWin and an AMD graphics card.

## Use it

Start the engine first, so that the window finds the compositions at once:

```bash
run=$(mktemp -d)
python3 window/tests/library.py "$run/library"      # a few compositions, remarks and projects
export AUTOMEDIA_TEST_LIBRARY=$run/library AUTOMEDIA_TEST_PORT=28790 AUTO_PROJECTS_FILE=$run/projects.json
out/native/automedia daemon --library "$run/library" --port 28790 & engine=$!

cat > "$run/steps.txt" <<EOF
size 1280 800
wait 500
tap The paper boat
wait 500
shot $run/film.png
key S
type Make the boat bigger
shot $run/remark.png
key Enter
see Sent
EOF
KWIN_LOG=$run/screen.log kit/tools/hidden window/start --script "$run/steps.txt"; echo "ended with $?"

kill $engine
```

Then look at the pictures. 0 means that every step worked. Otherwise the last
line says which step failed, and why. A script has about 30 seconds.

An empty folder as the library shows the window as it is on the first day.

## Steps

| Step | What it does |
| --- | --- |
| `size W H` | the window's size. As the first line, it opens that big |
| `wait MS` | lets time pass |
| `tap WORDS` | clicks on these words, wherever they stand |
| `see WORDS`, `gone WORDS` | stops with an error unless the words are there, or are gone |
| `click X Y`, `right X Y`, `move X Y` | the mouse, from the window's top left |
| `press`, `release` | holds the mouse button, and lets go |
| `wheel X Y` | scrolls, down and to the right |
| `key NAME` | a key, such as `key S`, `key Ctrl K`, `key Enter`, `key Esc`, `key →` |
| `type WORDS` | types |
| `shot FILE.png` | takes a picture. Give the whole path |

`play` in `kit/pkg/look/run.blood` has all of them.

## The ready-made tests

Each program in `window/tests` tries one thing in the same way, and takes a
folder for its pictures:

```bash
python3 window/tests/job.py "$run/pictures"      # from opening a film to the exported file
```

[`window/README.md`](../../../window/README.md) says what the others try, and
how they run on Windows.

## When it doesn't work

- **The script ends with 1 before the first picture, without a word:** the
  folder for `KWIN_LOG` doesn't exist. Without that variable it is `build/`.
- **"waited in vain":** the window had no answer from an engine. Check that the
  engine runs, and on the same port as `AUTOMEDIA_TEST_PORT`.
- **"Address already in use":** an engine from before still runs there. Stop
  the one you started, by its number, or take another port.
- **A composition has no picture yet:** the first one takes a few seconds. Add a
  `wait`.
