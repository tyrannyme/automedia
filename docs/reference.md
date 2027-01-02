# Automedia reference

The details behind the [README](../README.md).

## Projects

Projects live in the library, which defaults to Automedia's folder for user data (`~/.config/Automedia` on Linux, `%APPDATA%\Automedia` on Windows, `~/Library/Application Support/Automedia` on macOS):

```text
compositions/<composition-id>/
├── composition.json       # name, size, frame rate, duration, background
├── media.json              # audio/video/image/block/music tracks and markers
├── controls.json           # range, color, toggle, and select controls
├── blocks/<asset>/         # visual clip: index.html, style.css, script.js
├── music/<asset>/          # music clip: authored pattern.js
├── assets/                 # project-local media files
└── exports/                # completed export files
```

Save project writes a `.automedia` zip of the authored tree plus its poster. Import creates a new library item with a new id by default. Exports, activity logs, and generated music runtime files stay out of the snapshot. The live project remains in the library.

Use `automedia import project.automedia` for a new copy. To replace an existing composition, use `automedia import project.automedia --id <compositionId>` or pass `compositionId` with `path` to the MCP tool `import_project`. The id, creation date and library position stay the same. An unknown id fails. The result includes `backupPath`, the previous folder in the library’s `compositions/.trash/`, including its local edits, exports and activity. To restore it, close Automedia's window and stop the engine, move the replacement folder out of the library, then move the backup back under `compositions/` using the original id as its folder name.

Projects default to 800×600 at 30 fps for three seconds with a transparent background. Composition sizes can range from 1 to 16,384 pixels, frame rates from 1 to 240 fps, and durations up to one hour.

Agents write the code of blocks and music. In the window, a person says what to change, and changes values, layers and markers by hand; **Show the files** opens the folder for an editor of their own. File writes use etags, so an agent or another process cannot silently overwrite a newer version. `composition.json` is managed through composition settings and cannot be written as a loose file. Music runtime HTML, CSS, and transport are generated and cannot be written as loose files.

## Runtime API

Automedia injects `window.automedia` into the project document. Use `registerRenderer` when a frame needs JavaScript-driven painting:

```js
const canvas = document.querySelector("canvas");
const context = canvas.getContext("2d");

window.automedia.registerRenderer(({ frame, width, height }) => {
  context.clearRect(0, 0, width, height);
  context.fillRect(frame * 4, 20, 40, 40);
});
```

A renderer gets `frame`, `timeSeconds`, `timeMs`, `fps`, `width`, `height`, `durationSeconds`, and `controls`, which holds the value of each control by its id. `validate` finds a name that isn't among them. The runtime also exposes `ready`, `seek`, `setControls`, `getDiagnostics`, and `getMediaDiagnostics`. Query `get_runtime_types` over MCP for the full TypeScript contract.

A block is laid out before its script runs, even when its clip starts later, so the script can measure text with `getBBox()` or `getBoundingClientRect()`. Wait for `document.fonts.load(...)` first when the text uses a font of its own.

The bundled import map provides pinned versions of Three.js, Motion, the Tailwind browser build, Strudel (`@strudel/web`), and vGPU (`vgpu`). vGPU blocks can fetch project-local `.wgsl` files and draw deterministic WebGPU frames from `registerRenderer`. The built-in `vgpu-shader` example renders into an offscreen vGPU target and reads the pixels into a 2D canvas so Chromium captures the same frame in previews, thumbnails, and headless exports. Query `get_runtime_catalog` for the versions available to a project.

Every block loads the Tailwind browser build, so Tailwind's Preflight reset applies whether or not the block uses Tailwind classes. Among other things, it makes `img`, `video`, `canvas`, `svg`, and `iframe` `display: block`, and gives `img` and `video` `height: auto`. Automedia lifts Preflight's `max-width: 100%` on `img` and `video`, so an image given a width keeps it, even past its container; add `max-w-full` (or `max-width: 100%`) to cap one.

## Music

`create_music_block` adds a first-class `music` clip. Authors write one file, `music/<asset>/pattern.js`, that exports a Strudel pattern:

```js
import { add, note, perlin, sine, stack, voicings } from "@strudel/web";

// Official Strudel getting-started showcase, rewritten onto built-in synths.
export default function pattern(gain) {
  const drums = stack(
    note("c1")
      .s("sine")
      .struct("x")
      .decay(0.14)
      .sustain(0)
      .gain(0.5 * gain),
    note("g2")
      .s("triangle")
      .struct("[~ <x!3 x(3,4,2)>]")
      .decay(0.08)
      .sustain(0)
      .gain(0.28 * gain),
    note("c6")
      .s("square")
      .struct("x*8")
      .decay(0.025)
      .sustain(0)
      .lpf(9000)
      .gain(0.07 * gain),
  );
  const bass = note("<a1 b1*2 a1(3,8) e2>")
    .off(1 / 8, (x) => x.add(12).degradeBy(0.5))
    .add(perlin.range(0, 0.5))
    .superimpose(add(0.05))
    .decay(0.15)
    .sustain(0)
    .s("sawtooth")
    .gain(0.32 * gain)
    .cutoff(sine.slow(7).range(300, 5000));
  const chords = voicings("lefthand", "<Am7!3 <Em7 E7b13 Em7 Ebm7b5>>")
    .superimpose((x) => x.add(0.04))
    .add(perlin.range(0, 0.5))
    .note()
    .s("sawtooth")
    .gain(0.12 * gain)
    .cutoff(500)
    .attack(1);
  return stack(drums, bass, chords).slow(3 / 2);
}
```

The default is the official Strudel getting-started showcase, rewritten onto built-in synths so it works offline. The bassline, lefthand voicings, and Euclidean snare figure stay; dirt-sample drums become sine/triangle/square hits. The runtime wrapper, playback, mute, and volume stay managed and are not part of the HTML/CSS/JS block flow. Music clips are unmuted. Agents edit the pattern with `write_file` on `music/<asset>/pattern.js`. Sample banks are optional and need a network.

## Engine and CLI

`npm install -g github:tyrannyme/automedia#cli` installs the `automedia` command from the `cli` branch, which holds the latest release with everything built into `cli/`, so it needs no build step. `main` never carries built files. The command is the whole engine, a native program from `command/`, one each for Linux and Windows on x64 and for Macs with Apple silicon. `bin/automedia.cjs` starts it. The app carries the same program. Its texts for agents are in `automedia.json`, which `pnpm build:cli` writes from `src/engine/mcp.ts`.

`automedia mcp` is a small relay. It holds no state and renders nothing. On its first tool call it finds the engine for the library, or starts one in the background, and forwards every call to it. All agents share that engine and one headless Chromium, in which each validation, export, and thumbnail gets its own browser context. Exports run a few at a time, taken from each agent in turn, so one agent's batch cannot starve another's. The engine exits after 30 idle minutes, and the next call starts it again.

```text
automedia guide [TOPIC]                how to work with it, for you or your agent
automedia TOOL --input '{…}' [--json]  run any tool that MCP has
automedia TOOL --help                  the fields of that tool
automedia mcp                          stdio MCP for one agent
automedia import FILE [--id ID]        import a project file, or replace that composition with it
automedia daemon                       run the engine in the foreground
automedia status                       show the running engine
automedia stop                         stop it
```

`automedia create_composition --input '{"name":"Dawn","kind":"film"}' --json` does what the MCP tool of that name does. `--input -` reads the JSON from stdin. Without `--json`, an answer longer than 1000 bytes is cut short, and its last line says so. With `--json` it is whole, on one line. A tool whose answer is a list gives it as `{"result":[…]}`, here and over MCP, because an MCP answer has to be an object. When a field is wrong, the error names it and says what it can be.

Options: `--library <dir>` serves another library (`AUTOMEDIA_LIBRARY`), and `--port <n>` runs a second engine beside the first (`AUTOMEDIA_LOOPBACK_PORT`). On `daemon`, `--idle-minutes <n>` sets the idle exit (`0` never exits), and `--export-slots <n>` and `--render-slots <n>` set how much runs at once. The defaults are one export per six cores, and one validation or thumbnail per four cores, between two and six. The default library is the window's, so agents' compositions appear there. An engine started in the background logs to `engine.log` in the library.

Agents can share one library because the engine serves it alone. Claim a composition with `claim_composition` before writing it. Export jobs report an absolute `outputPath`. Files are named after the project: `four-chords.mp4`, `four-chords-f79.png` for a still at frame 79, and `four-chords-2.mp4` when the name is taken. `exports/.exports.json` maps each file back to its job id.

Thumbnails are for people, so the engine renders them only while a window is open. Edits made with no window open leave thumbnails stale until one connects.

## Localhost services

The engine listens on `127.0.0.1:47821`:

- `POST /mcp` for Streamable HTTP MCP, for clients that prefer it to stdio and for the native command's relays
- `POST /api/<operation>` for the window
- `GET /health` for the engine's version, library, and process, and whether it is busy
- `GET /events` for server-sent library and export events
- `GET /compositions/<id>/content/<path>` for rendered project files
- `GET /compositions/<id>/exports/<job-id>` for completed exports
- `GET /compositions/<id>/thumbnail.png` for the project poster, and `?t=<seconds>&h=<pixels>` for one frame at that time, 16 to 240 pixels tall, as the strips under the needle use

`--port <n>` or `AUTOMEDIA_LOOPBACK_PORT` names another port.

## MCP tools

- Projects: `list_compositions`, `get_composition`, `create_composition`, `update_settings`, `delete_composition`, `save_project`, `import_project`, `import_asset`, `get_activity`, `list_examples`, `reorder_compositions`, `claim_composition`, `release_composition`, `workspace_status`
- Sorting into projects: `list_projects`, `set_project`, `rename_project`
- What the person says: `remark_list`, `remark_wait`, `remark_show`, `remark_answer`
- Files: `list_files`, `read_file`, `write_file`, `delete_file`
- Media: `get_media`, `probe_media`, `create_block`, `create_music_block`, `put_track`, `delete_track`, `put_marker`, `delete_marker`
- Controls: `list_controls`, `put_control`, `delete_control`
- Runtime: `get_runtime_catalog`, `get_runtime_types`
- Quality and export: `validate`, `start_export`, `get_export`, `cancel_export`

`delete_composition` moves a project into `.trash`. `workspace_status` reports export jobs and composition leases, for one composition when given a `compositionId`. Results name compositions `compositionId` and export jobs `jobId`, as inputs do. Claim a composition before parallel writes. `start_export` runs validation first and queues jobs, which share the engine's export slots with every other agent's. Pass it a `path` to also save the finished file there. While a GIF, WebP, MP4, or WebM job captures, `get_export` reports `frame` of `frames`. MP4 and WebM capture spreads frames over a farm of headless browsers, one per two cores (and per gigabyte of memory) up to sixteen. Each browser draws a frame only when told to, after the composition has seeked and every shown video has handed over its new frame, so no frame is half drawn or from another time. Videos whose keyframes sit more than ten frames apart are first copied to seek proxies with a keyframe every ten frames, and kept in `cache/seek-proxies` in the library for the next export; previews play the originals. Music renders offline, much faster than real time, aligned to the music's first beat. MP4 encodes H.264 with x264, and WebM VP9 with libvpx, both in the encoder that comes with Automedia. Both formats are tagged BT.709, limited range. `import_asset` copies an image, font, text (`.txt`, such as a font's licence), or media file from disk into `assets/`. `validate` seeks to the start of every clip after its fonts load and reports uncaught errors and rejected promises from scripts and renderers. It also reports what is most likely a mistake though nothing failed, with `"blocksExport":false`: a renderer that reads a name it isn't given, a script in the block's folder that no page loads, and a page larger than the composition. Such an issue makes `ok` false and never stops an export. Supported formats are PNG, GIF, WebP, MP4, WebM, MP3, WAV, and OGG. PNG can capture a single time; GIF, WebP, MP4, and WebM render the full composition. MP3, WAV, and OGG export audio only. Sound is always exported at 48 kHz, whatever its sources have. MP4 and WebM require even dimensions. WebM (VP9) preserves transparency. MP4 (H.264) can't: where a composition is see-through, an MP4 has black behind it, or the colour given to `start_export` as `background`, such as `#ffffff`. The answer says so, and the composition stays as it is. Scrollbars are never in a picture. Width and height go from 1 to 16384, the frame rate from 1 to 240, and the length up to 3600 seconds.

## Website

`site/` is [automedia.tyranny.me](https://automedia.tyranny.me): static files served by a Cloudflare Worker, with no build step. `site/public/index.html` holds all the text and works without scripts. `room.js` and `stage.js` draw the room live in WebGL 2. Where that is missing or too slow, `steps.js` shows pictures drawn ahead by `site/stills.cjs`. Files in `site/public/art/v1/` are cached for a year, so when one changes, start a `v2` folder.

Every animation in the [gallery](https://automedia.tyranny.me/gallery/) is a composition under `site/gallery/<id>/` (`meta.json`, `body.html`, `style.css`, `script.js`, plus any extra files) rendered through the real export queue into `site/public/gallery/`, along with the `gallery.json` manifest the page reads. The cards in `site/public/gallery/index.html` are what a visitor without scripts sees, so keep them in step:

```bash
SITE_GALLERY=1 pnpm exec vitest run src/engine/write-site-gallery.test.ts
SITE_GALLERY=1 SITE_GALLERY_ONLY=aurora,knot pnpm exec vitest run src/engine/write-site-gallery.test.ts
```

Deploy with `wrangler deploy` from `site/`.

## Releases

A release begins with a `vX.Y.Z` tag on `main`. The tag sets the version, so `package.json` is not bumped per release, and the part of `CHANGELOG.md` with that version becomes the notes: without one nothing is built. Nothing starts by itself: `gh workflow run release.yml --ref vX.Y.Z` builds a GitHub release as a draft. Try the files of the draft, then publish it with `gh release edit vX.Y.Z --draft=false --latest`. `.github/workflows/apps.yml` builds, tests and packs everything, for a release or started by hand. It makes the AppImage, the Windows setup, the Mac disk image, and the `latest*.yml` files that installed apps read, starts each of them on a fresh machine, and adds the source of the encoder, as its licence asks. After publishing, `.github/cli-branch.sh` puts the commands of all systems together for the `cli` branch, which is what `npm install -g github:tyrannyme/automedia#cli` installs. Its first lines say how to push them. A push to `main` runs only the quick checks.

The apps look for a newer release by themselves and offer it in their title bar.

## Repository layout

```text
bin            The automedia command's entry point
docs           README pictures, and these pages
cli            The built command and engine, refreshed by each release
command        The engine and the automedia command, in Blood
window         The app's window, in Blood
kit            The parts the window shares with other tools, as they came
src/engine     What runs in the pages, the examples and the texts of the MCP tools; also the older engine
src/shared     Schemas, clock, limits, and runtime types
src/cli        The older command, and what writes automedia.json
src/main       The older Electron app, with src/preload and src/renderer. Releases no longer contain it
fixtures       Media copied into media-backed examples
site           automedia.tyranny.me and the compositions behind its gallery
tools/oxlint   Local oxlint rules
.agents/skills Agent skills, including run-automedia for using the window without a screen
```
