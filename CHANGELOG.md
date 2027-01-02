# Changelog

Notable changes to Automedia. Releases also list every merged pull request.

## 0.9.3 (2 Jan 2027)

Somebody who had never seen Automedia made a film with it and wrote down where they got stuck. Those places are mended.

- An MP4 always works. Where your film is see-through it gets black behind it, or a colour you choose right there.
- What you begin as a film stays a film, also while nothing moves in it yet.
- Ctrl+Left, Ctrl+A and the other editing keys work in every field. To choose everything a search found, press Down and then Ctrl+A. A click in a number picks all of it, and a number that's too large is refused in words.
- After an update restarts Automedia, you can still undo what you did before it.

### For agents

- `validate` also finds a name that a renderer isn't given, a script that no page loads, and a page larger than the composition.
- Errors name the field that is wrong and what it can be.
- `automedia --help` lists `guide` and how to run any tool from the command line.

## 0.9.2 (2 Jan 2027)

Small repairs. A remark near the right edge no longer hides the spot it is about, Escape on the wall does nothing, and the search says which version you have.

- Type "update" in the search to see your version and when Automedia last looked for a newer one.
- On Windows, Automedia opens when its setup is done.
- The Mac app has a new icon.

## 0.9.1 (1 Jan 2027)

Remarks made by clicking on a film could land beside the spot. Now they land where you click.

Automedia has its new icon everywhere: in the menu, the setup and the app.

### Coming from 0.8.0

- **Linux:** open Automedia once more after the update.
- **Windows:** download the setup and run it once. 0.8.0 can't find updates there.

## 0.9.0 (1 Jan 2027)

Automedia has a new window, where you tell your agent what to change: click the spot in the picture and say it. The download is 12 to 26 MB, it opens in under a second, and it no longer needs Node.js. Your library stays as it is.

**On Linux, open Automedia once more after this update.** 0.8.0 puts the new version in its place and closes, but most times it can't start it. Later updates restart by themselves.

**On Windows, download Automedia-0.9.0-Setup.exe and run it once.** Older versions can't find updates there. Close Automedia first. The setup shows no window: give it half a minute, then open Automedia from the Start menu. Later updates install from inside Automedia.

### New

- Say what to change. Click a spot in the picture, mark a stretch of time, or just type. Your agent gets your words with the picture and the time, answers them, and hears when you approve.
- Hold B to see how it was before the last change, at the same frame.
- Everything you made hangs on one wall: today, yesterday and earlier, with what waits for you first. Sort compositions into projects, and search through all of them.
- What you change by hand can be undone, also a composition you deleted. Where an agent changed the same thing meanwhile, its work stays and Automedia says so.
- An export goes on where it stopped when the computer or the engine was interrupted.
- A finished export is checked: its pictures are counted, its length is measured, and Automedia says when nothing can be heard in it.
- A Mac app for Apple silicon.
- Agents have everything over MCP and on the command line: `automedia --help` lists it. They can wait for your words instead of asking again and again.

### Changed

- The engine and the window are native programs, written in [Blood](https://blood-lang.org). Neither Node.js nor Electron is needed any more.
- The `automedia` command from npm is the whole engine now. It still takes Node.js 22.18 to install and start it.
- On Linux, the app and the command need glibc 2.35 or newer: Ubuntu 22.04, Debian 12, Fedora 36.

### Gone

- The code editor, the music editor and the light theme. Agents write the code now, and **Show the files** opens a composition's folder for your own editor.
- This version doesn't run on Macs with an Intel processor or on Linux on ARM. They stay on 0.8.0, and the `automedia` command there says how to install it.

### The first start

- Windows may warn about the setup, because it isn't signed: choose "More info", then "Run anyway".
- macOS doesn't open the app the first time, because Apple hasn't checked it. Try once, then open System Settings, Privacy & Security, and choose "Open Anyway".
- The first picture needs a headless Chromium of 110 to 150 MB, which Automedia fetches once.

## 0.8.0 (31 Dec 2026)

- Video clips export on older NVIDIA drivers. If the hardware encoder cannot start, Automedia retries in software.
- Exports wait for block and music scripts to finish loading. This fixes missing or incorrect frames in projects like the vGPU shader example.
- MP4 files at the default quality were 29% smaller across five examples. The highest quality setting stays the same.
- MP3 files play from the first beat through the end of the mix without extra silence in players that support gapless playback.
- Long GIF and lossless WebP exports write one frame at a time. The old 1.5 GB limit on uncompressed WebP frames is gone. Frame decoding and encoding run off the main thread.
- Import a snapshot with `automedia import project.automedia`. Add `--id <compositionId>` or pass `compositionId` to the MCP tool `import_project` to replace a project. The previous folder, including local edits, exports and activity, stays at the returned `backupPath`. Leaving out the id makes a new copy.

## 0.7.1 (31 Dec 2026)

### Fixed

- WebM exports work on every Windows PC. On processors without AVX-512, which is most of them, the first frame crashed the engine, with or without sound. Windows now encodes VP9 with the encoder in Chromium. ([#4](https://github.com/tyrannyme/automedia/issues/4))
- A block's script can measure its layout as it runs: `getBBox()`, `getComputedTextLength()`, and `getBoundingClientRect()` return real sizes instead of zero, even in a clip that starts later. ([#16](https://github.com/tyrannyme/automedia/issues/16))

### Changed

- The studio runs on Electron 45, and exports render in Chromium 161. The first export after updating downloads it.
- Compositions get Motion 13.5.1, Strudel 1.4.0, Tailwind CSS 4.3.5, and vGPU 0.3.1. Three.js stays at 0.185.1.

## 0.7.0 (25 Dec 2026)

### Changed

- The `automedia` command is now a small native program, written in [Blood](https://github.com/anomalyco/blood). Every agent keeps an `automedia mcp` running, and 15 of them now take 3.8 MB of memory instead of 684 MB. It answers in 4 ms instead of 238 ms.
- This applies to Linux on x64 and Macs with Apple silicon. Other systems run the same command on Node, as before. On Windows, the README shows how to point an agent at the native program.
- Existing MCP settings keep working. Restart your agents to get the new command.
- The engine and the studio still need Node 22.18 or newer.

## 0.6.2 (11 Dec 2026)

### Fixed

- WebM exports keep transparent backgrounds and translucent pixels, even with sound. The studio offers WebM when a transparent project can't export as MP4.

## 0.6.1 (13 Nov 2026)

### Fixed

- MP4 quality sets the picture's quality. On a busy 1080p60 project, quality 20 is now about 4 Mb/s and 100 about 49 Mb/s; before, every quality encoded the same, about 3.4 Mb/s on that project, and detailed motion broke into blocks.
- MP4 and WebM frames are coded against the ones before them again. Every captured frame was being coded on its own, which cost MP4 its detail and made a WebM about four times larger than it needed to be.
- MP4 files keep to the H.264 level they declare, at least 4.1, so hardware players can decode them.

## 0.6.0 (27 Oct 2026)

### Breaking

- Exports are named after the project instead of the job id: `four-chords.mp4`, `four-chords-f79.png` for a still at frame 79, and `four-chords-2.mp4` when the name is taken. Scripts that built a path from the job id should read `outputPath` from `get_export` instead. `exports/.exports.json` maps each file back to its job, so content URLs keep working, including for exports made before this release.

### Changed

- The studio is redesigned around the picture. Open projects are tabs in the titlebar and Home is a gallery of every project, so the project sidebar is gone. The picture is the largest thing on screen, with a player under it and the editing tools on the timeline's own bar.
- Clips show what is in them: visual blocks and videos as filmstrips of their own frames, audio as its waveform. The clip's colour is a dot on its label.
- With nothing selected, the side panel is the project's dashboard: controls, what the agent just did, media, and finished exports. Select a clip and it becomes the clip. Below 1000 px wide it opens as a sheet.
- While an agent holds a project, the titlebar names it and what it just did, and its tab shows its initial. Click for its recent activity, grouped into bursts, and the time left on its claim.
- The export dialog shows the frame at the playhead and the file you will get, groups formats by what they make, counts real frames while it runs, and ends with a receipt you can play.
- Code mode shows its save status, and when an agent writes the same file first, it pauses autosave and shows what each of you changed.
- Controls: colour wells, segmented choices for short selects, and full-width sliders.
- Text that only labels a value is darker in light mode and lighter in dark mode, so it passes WCAG AA everywhere.

### Added

- First run offers templates beside the MCP setup for connecting an agent.
- A New sheet with every engine example, and a command palette on Ctrl K / ⌘K.
- `GET /compositions/<id>/thumbnail.png?t=<seconds>&h=<pixels>` renders one frame at that time, as the timeline's filmstrips use.
- `claim_composition` and `release_composition` send studio events, so the studio shows a claim as soon as an agent makes it.
- `AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH` points the engine at a Chromium headless shell you've already installed, for cloud computers and sandboxes that can't download one on first render. Every browser the engine starts uses it, including the video frame farm. A bad path or a failed launch is an error; Automedia never downloads or falls back to another browser when it's set. See [Headless cloud rendering](docs/cloud.md).

### Fixed

- Coming back to a project's tab no longer shows its first frame under the right clock.
- The trash dialog says what really happens: the project folder moves into the library's `compositions/.trash/`.

## 0.5.0 (27 Oct 2026)

### Breaking

- Images and videos in blocks are no longer capped at their container's width. Tailwind's Preflight, which every page loads, sets `max-width: 100%` on `img` and `video`; Automedia now lifts that, so an image keeps the width it's given. A block that relied on the cap to fit an image to its container needs `max-w-full` (or `max-width: 100%`) on it.

### Fixed

- MP4 and WebM exports no longer capture frames from the wrong time, or half drawn, when a block renders asynchronously and the composition has music.
- Rendered music starts on its first beat, not about 0.1 s late.
- MP4 and WebM exports no longer show a video clip's earlier frame, or a black frame, just after a cut.
- `import_asset` accepts `.txt` files, such as a font's licence.

### Changed

- MP4 and WebM exports are many times faster. Frames are captured by a farm of headless browsers that draw only on command, one per two cores up to sixteen. Videos get seek proxies, built on an NVIDIA GPU when there is one and cached in the library's `cache/seek-proxies`. Music renders offline instead of in real time. H.264 encodes with NVENC when available. A 65 s 1080p60 trailer with six video clips and music went from 17 to 25 minutes to about 31 s (41 s the first time, while it builds the proxies) on 24 cores with an NVIDIA GPU.
- MP4 and WebM exports are BT.709 and tagged so. They used to be BT.601 and untagged, so players could show colours slightly off.
- `get_export` reports `frame` of `frames` while a GIF, WebP, MP4, or WebM export captures.
