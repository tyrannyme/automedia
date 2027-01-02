<p align="center"><img alt="Automedia. Make videos from HTML with your AI agent. A video frame reading Am7 stands next to the script that draws it." src="docs/banner.png"></p>

<p align="center">
  <a href="https://github.com/tyrannyme/automedia/actions/workflows/ci.yml"><picture><source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/github/tyrannyme/automedia/ci.svg?variant=outline&amp;size=sm&amp;font=geist&amp;animate=glow&amp;mode=dark"><img alt="CI status" src="https://shieldcn.dev/github/tyrannyme/automedia/ci.svg?variant=outline&amp;size=sm&amp;font=geist&amp;animate=glow&amp;mode=light"></picture></a>
  <a href="https://automedia.tyranny.me"><picture><source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/badge/site-automedia.tyranny.me-71717A.svg?variant=secondary&amp;size=sm&amp;font=geist&amp;logo=googlechrome&amp;mode=dark"><img alt="Website" src="https://shieldcn.dev/badge/site-automedia.tyranny.me-71717A.svg?variant=secondary&amp;size=sm&amp;font=geist&amp;logo=googlechrome&amp;mode=light"></picture></a>
  <a href="LICENSE"><picture><source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/badge/license-Apache--2.0-71717A.svg?variant=secondary&amp;size=sm&amp;font=geist&amp;logo=apache&amp;mode=dark"><img alt="Apache 2.0 license" src="https://shieldcn.dev/badge/license-Apache--2.0-71717A.svg?variant=secondary&amp;size=sm&amp;font=geist&amp;logo=apache&amp;mode=light"></picture></a>
  <a href="https://blood-lang.org"><picture><source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/badge/Blood-0.0.30-71717A.svg?variant=secondary&amp;size=sm&amp;font=geist&amp;mode=dark"><img alt="Written in Blood 0.0.30" src="https://shieldcn.dev/badge/Blood-0.0.30-71717A.svg?variant=secondary&amp;size=sm&amp;font=geist&amp;mode=light"></picture></a>
  <a href="https://www.typescriptlang.org/"><picture><source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/badge/TypeScript-7-3178C6.svg?variant=secondary&amp;size=sm&amp;font=geist&amp;logo=typescript&amp;mode=dark"><img alt="TypeScript 7" src="https://shieldcn.dev/badge/TypeScript-7-3178C6.svg?variant=secondary&amp;size=sm&amp;font=geist&amp;logo=typescript&amp;mode=light"></picture></a>
</p>

Make stills, animations, and videos out of HTML, CSS, and JavaScript. Your AI agent writes them. You watch, click what should change, say it, and export.

Everything renders on your machine, in Chromium. What you see in the preview is exactly what gets exported. The banner above is an Automedia export.

![Automedia's window plays a film of northern lights. A yellow mark sits on a purple streak, and beside it someone writes: More green here, less purple.](docs/window.png)

## Features

- **A project is a web page with a clock.** Animate with CSS, canvas, Three.js, Motion, Tailwind, WebGPU shaders, or anything else that runs in a browser.
- **Music built in.** Write songs in code with [Strudel](https://strudel.cc), and they export with the video.
- **Every common format.** PNG, GIF, WebP, MP4, WebM, MP3, WAV, and OGG, with transparency where the format allows it.
- **Made for agents.** Agents work through MCP, and many of them can share one library at the same time. They don't need the app open.
- **Say what to change.** Click a spot in the picture or mark a stretch of time. Your agent gets your words with the picture and the time, and answers them.
- **Controls.** Add sliders, colors, toggles, and dropdowns to make one design render many ways.

See what it can make at [automedia.tyranny.me](https://automedia.tyranny.me).

## Install

Download the latest build from [Releases](https://github.com/tyrannyme/automedia/releases): an AppImage for Linux (x86-64, glibc 2.35 or newer), a setup for Windows, or a disk image for Macs with Apple silicon. They update themselves, and need nothing else installed.

The setup and the Mac app aren't signed yet. On Windows, choose **More info**, then **Run anyway**. The setup shows no window: give it half a minute, and Automedia opens. On a Mac, try to open it once, then go to System Settings, **Privacy & Security**, and choose **Open Anyway**.

Open the app. **Copy what your agent needs** gives you the line your agent takes, and **New** starts from an empty composition or one of the examples. Click the picture to say what to change.

## Use it with an agent

With the app installed, its menu has **Copy what your agent needs**: paste that to your agent. Without the app, install the `automedia` command, which takes Node.js 22.18 or newer:

```bash
npm install -g github:tyrannyme/automedia#cli
```

If you have the app, skip this step. If the system owns npm’s folder, `npm install -g` fails with `EACCES`. You can use `pnpm add -g github:tyrannyme/automedia#cli` or run `npm install -g` with `sudo`. To give npm a folder of your own instead, run `npm config set prefix ~/.local`, put `~/.local/bin` in your `PATH` and try again.

Then add `automedia` to your agent's MCP servers:

```json
{
  "mcpServers": {
    "automedia": {
      "command": "automedia",
      "args": ["mcp"]
    }
  }
}
```

The first render downloads a headless Chromium, which takes a minute. To update, run the install command again.

Each agent runs its own `automedia mcp`, which takes about 2 MB. They all share one engine, which starts by itself. On Windows, Node stays beside it. To avoid that, use the full path of `automedia-win32-x64.exe` as the command: it is in `automedia/cli` in the folder `npm root -g` prints.

The agent's compositions show up in the app as it works, but it doesn't need the app open.

For pre-provisioned browsers and CPU-only cloud testing, see
[Headless cloud rendering](docs/cloud.md). Set `AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH`
to use a compatible headless shell without a first-render download.

## Write a composition

A composition is a normal web page. To draw each frame yourself, register a renderer:

```js
const canvas = document.querySelector("canvas");
const context = canvas.getContext("2d");

window.automedia.registerRenderer(({ frame, width, height }) => {
  canvas.width = width;
  canvas.height = height;
  context.fillRect(frame * 4, 20, 40, 40);
});
```

A renderer gets `frame`, `timeSeconds`, `timeMs`, `fps`, `width`, `height`, `durationSeconds` and `controls`, the values a person can change, by their names.

Automedia steps through frames one at a time, so exports are smooth no matter how slow a frame is to draw.

## Build from source

You need [Blood](https://blood-lang.org) 0.0.30 and Clang. For the pages and examples that the programs carry, you also need Node.js 22.18+, pnpm 11+, and [Socket Firewall](https://socket.dev) (`sfw`) on `PATH`.

```bash
PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 sfw pnpm install
pnpm build:cli && node command/stage-runtime.mjs out/native
command/build-codecs linux && cp -R out/codecs/linux/{ffmpeg,notices} out/native/
window/build-engine && window/build
```

On a Mac, it is `command/build-codecs mac` and `out/codecs/mac`. `out/native/automedia-window` is the app then, and `out/native/automedia` the command. [window/README.md](window/README.md) has the tests, the Windows build and the packages.

| Command          | What it does                                                        |
| ---------------- | ------------------------------------------------------------------- |
| `pnpm check`     | Lint, check formatting, and type-check what runs in the pages       |
| `pnpm test`      | Test it                                                             |
| `blood test`     | Test the engine. `kit/tools/test automedia.window` tests the window |
| `window/package` | Make the AppImage and the Windows setup, or the Mac app             |

## Learn more

[docs/reference.md](docs/reference.md) covers the project format, runtime API, music, the engine and its CLI, the MCP tools, the localhost API, the website, and releases.

## License

Automedia is licensed under the [Apache License 2.0](LICENSE).
