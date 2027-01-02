# The window

Automedia's window, written in [Blood](https://blood-lang.org) 0.0.30. It stands beside the engine (`../command`), starts it when none runs, and talks to it over HTTP. [`person.md`](person.md) lists what a person can do in it and where. What it shares with other tools is the kit in `../kit`: a copy of one published archive, named with its checksum in `kit/pin.json`. Nothing in that folder is ever changed here. A new kit replaces it whole.

## Build and test

```sh
window/build-engine      # out/native/automedia
window/build             # out/native/automedia-window; --dev is quicker to make
window/build-windows     # both for Windows, to out/windows; needs a Windows PC you reach with ssh
kit/tools/test automedia.window                                   # the window's own tests
kit/tools/whole kit/pin.json --archives FOLDER_WITH_THE_ARCHIVE   # the kit is as it came, and nothing works around it
```

The programs in `tests` use the window as a person does, each on a hidden screen (KDE's KWin and an AMD graphics card) with a library of its own. `python3 window/tests/job.py` does a whole job, from opening a film to the exported file. The others each try one thing that goes wrong for people: a second start, a port that is taken, a full disk, a crash while they type, an export that is cut off, many heavy pictures. `projects.py` sorts, moves, renames, merges and takes apart, `answers.py` goes through what agents answered, `before.py` holds the last version against the new one, `flies.py` films a picture on its way from the wall and home, and `presses.py` holds and lets go where a menu comes up under the mouse. On Windows, `on_windows.py TEST…` runs the same programs on a desktop nobody sees. None of them touches your own library, nor the names of projects that all the tools share.

`kit/tools/walk app.json` goes everywhere by itself. It opens every button, menu and command, leaves each one every way, and compares what is left with the place as it was. `--marks` checks that a remark stands where one clicked, and `--escape` that Escape always leads to the wall. A place by its name, such as `kit/tools/walk app.json film`, is walked alone. It needs bubblewrap, and shows no window.

To measure how a film plays, give the window `--measure SECONDS`, and `--times FILE` for when each picture went up. `tools/heard` records what would be played without a sound, and `tools/sync` says how far sound and picture lie apart. Measure with sound on Windows too: a muted film goes by another clock.

## Make the packages

```sh
window/package 0.9.0 out/release
```

This makes the AppImage, the Windows setup, and the two files the updater reads. It publishes nothing. For the Windows setup it needs NSIS, which Electron Builder keeps in its cache (`NSIS_DIR` names another place), and the headers of MinGW-w64: `MINGW_INCLUDE` says where they are if they aren't installed.

Two tests go from one version to the next with copies of everything: `tests/update.py` on Linux and `tests/update_windows.py` on Windows. `public` takes a published version to what GitHub offers now: run it right after each release. `next` goes between two trials made with `--test-feed`, before one. Others begin with a real 0.8.0. None of them tells a program where to look for updates. Their first lines say what they need.

`tests/icons.py` takes the icons out of finished packages, out of the menu after an install and after an update, and on Windows out of a running window, and holds each against the files in `assets`.

On Linux, 0.8.0 replaces itself and closes, but most times it doesn't open the new version: it starts it from its own AppImage, which is gone by then. The first release after it has to say so in its notes: open Automedia once more.
