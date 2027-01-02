# The engine and the command

One native program, `automedia`, written in [Blood](https://blood-lang.org) 0.0.30. It is the command people and agents type, the small MCP relay that each agent starts, and the engine that keeps the library, draws the pictures and makes the files. Its entry is `programs/main.blood`. [The reference](../docs/reference.md#engine-and-cli) says how to use it, and [`REMARKS.md`](REMARKS.md) how remarks travel between a person and an agent.

Only one engine serves a library. It holds a lock there.

## Build

On Linux, from the root of the repository, with the packages of `package.json` installed:

```sh
pnpm build:cli                                   # the texts for agents
node command/stage-runtime.mjs out/native        # what runs in the pages, and the examples
command/build-codecs linux                       # the encoder, to out/codecs/linux
cp -R out/codecs/linux/{ffmpeg,notices} out/native/
window/build-engine                              # the program
```

After a change to the program, the last line is enough. `out/native` has to stay together: the program, `automedia.json`, `ffmpeg`, `runtime/` and `notices/`. It needs no Node and no other FFmpeg to run.

`.github/workflows/apps.yml` builds it for Windows and for Macs with Apple silicon, and `window/build-windows` builds it on a Windows PC of your own. The first lines of `build-codecs` say what each system needs.

Try it with a library and a port of its own, never with the one you work in:

```sh
out/native/automedia daemon --library "$PWD/out/test-library" --port 52981
```

## Test

```sh
kit/tools/test automedia        # the tests inside the code
.github/test-engine.sh          # author, remarks, projects and checks, on the built program
```

Each program in `tests` starts an engine with a library of its own. Their first lines say what they try and what they want. These stand alone:

| Program       | What it tries                                                    |
| ------------- | ---------------------------------------------------------------- |
| `author.py`   | the command and MCP on an empty library                          |
| `remarks.py`  | what a person says and what agents answer                        |
| `projects.py` | sorting into projects, renaming, merging, undoing                |
| `checks.py`   | exports of a long film: pictures, length, sound in step, the cut |
| `resume.py`   | an export goes on after the engine or a browser was killed       |
| `stranger.py` | what somebody new met on their first day                         |

Several others hold the program against the older engine in `src/engine`, picture by picture. They need Pillow, NumPy and psutil. `codec-bundle.py` fetches a decoder for them that doesn't come from this repository.

## The browser that draws

A composition is a web page, so Chromium draws it, without a window and without sound. The first picture fetches a pinned build, checks its sum and keeps it in the library's `cache/chromium`. A matching one from Playwright is used if it is there. `AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH` names another.

A frame may take 30 minutes before the engine gives up on it. `AUTOMEDIA_FRAME_TIMEOUT_SECONDS`, from 1 to 86400, changes that. Validating waits for a whole frame too, so `start_export` can take as long to answer. Other requests go on meanwhile.

An export spreads its frames over several browsers: one for two processor threads, at most sixteen, and at most one for each GiB of memory. `AUTOMEDIA_FARM_WORKERS` sets another number.

## The encoder

`build-codecs` makes an FFmpeg with only what Automedia needs. It has no network and no player. Because it contains x264, it is under the GPL, version 2 or later: whoever passes it on also passes on `notices/` and `codec-source.tar.gz`, which holds all its sources and the recipe.

| File | Made with        | Good to know                                                          |
| ---- | ---------------- | --------------------------------------------------------------------- |
| PNG  | Chromium         | Lossless, also see-through. One picture                               |
| GIF  | FFmpeg           | Colours are chosen for each frame. A point is see-through or it isn't |
| WebP | libwebp          | Lossless, also see-through. Every frame is stored whole               |
| MP4  | x264, AAC        | On the processor, never on the graphics card                          |
| WebM | libvpx VP9, Opus | Can be see-through                                                    |
| MP3  | LAME             | The bitrate is rounded to one that MP3 has                            |
| WAV  | 16-bit PCM       | Stereo, not compressed                                                |
| OGG  | Vorbis           | The quality from 1 to 100 becomes Vorbis's 0 to 10                    |

The quality of an MP4 sets two things together: how exact the picture is, and the most bits it may use. Without the second, film grain would make files many times larger. `h264_quality` in `encode.blood` has the table.

## Limits

- A saved project can have 8 GiB, and is read into memory as a whole.
- One thing writes to the library at a time. Saving, opening or copying something very large holds up other changes.
- The length of a media file is rounded to hundredths of a second.
- Requests need a fixed length. Chunked uploads are refused.
