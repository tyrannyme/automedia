# The window

Automedia's window, written in [Blood](https://blood-lang.org) 0.0.28. It stands beside the engine (`../command`), starts it when none runs, and talks to it over HTTP. [`person.md`](person.md) lists what a person can do in it and where. The folders in [`parts`](parts/NOTICE.md) are copies and stay as they came.

## Build and test

```sh
window/build-engine      # out/native/automedia
window/build             # out/native/automedia-window; --dev is quicker to make
window/build-windows     # both for Windows, to out/windows; needs a Windows PC you reach with ssh
window/tools/test        # the window's own tests
```

The programs in `tests` use the window as a person does, each on a hidden screen (KDE's KWin and an AMD graphics card) with a library of its own. `python3 window/tests/job.py` does a whole job, from opening a film to the exported file.

To measure how a film plays, give the window `--measure SECONDS`, and `--times FILE` for when each picture went up. `tools/heard` records what would be played without a sound, and `tools/sync` says how far sound and picture lie apart. Measure with sound on Windows too: a muted film goes by another clock.

## Make the packages

```sh
window/package 0.9.0 out/release
```

This makes the AppImage, the Windows setup, and the two files the updater reads. It publishes nothing. For the Windows setup it needs NSIS, which Electron Builder keeps in its cache (`NSIS_DIR` names another place), and the headers of MinGW-w64: `MINGW_INCLUDE` says where they are if they aren't installed.

Two tests go from one version to the next with copies of everything: `tests/update.py` on Linux and `tests/update_windows.py` on Windows. Each has `old`, from a real 0.8.0, and `next`, between two trials made with `--test-feed`. Their first lines say what they need.

On Linux, 0.8.0 replaces itself and closes, but most times it doesn't open the new version: it starts it from its own AppImage, which is gone by then. The first release after it has to say so in its notes: open Automedia once more.
