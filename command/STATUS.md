# Native Automedia engine

The native entry in this checkout runs the command, MCP relay, daemon,
library and render workers from one Blood 0.0.30 executable. The shipping
entry remains unchanged in purpose and still starts the Node engine.
Use a separate library and port for comparisons. Never point both engines
at one library, since only the native daemon honours the new lock.

## Acceptance run

The native engine passed the independent library check. The installed
0.8.0 release remains in place pending review of the window.

- Native rendered one PNG for each of 248 private composition copies.
  The reference engine failed to capture 12 screenshots. Of the 236 pairs
  available for comparison, 235 matched pixel for pixel. The remaining
  pair differed in a few pixels with no visible difference on inspection.
- The three demanding stills took 73, 65 and 275 seconds in this run.
  The slowest took 299 seconds with the reference engine. The separate
  concurrent stress test below ran under different load.
- Native finished all nine video exports faster than the reference engine.
  The revised MP4 sizes passed the comparison. The measurements below
  include the earlier runs and the quality cost of reducing the bitrate.

## Build and run

Run from the repository root with the locked workspace dependencies installed.

```sh
pnpm build:cli
bash command/build-codecs linux out/codecs
node command/build-native.mjs
out/native/automedia --help
out/native/automedia daemon --library "$PWD/out/test-library" --port 52981
```

The last command needs an unused port. Connect a client to
`out/native/automedia mcp` with the same options. The relay can start the
daemon itself. For Windows, cross-build the codec with the `windows` target,
place its directory under `out/codecs/windows`, and run the build script
with Blood and the Visual Studio C toolchain on Windows. The tested Windows
executable was built by emitting Blood IR targeting x86_64-pc-windows-msvc,
compiling the shards with Clang, then compiling the C sources and linking
on Windows with MSVC. The Windows build script itself remains untested.

Node and Vite stage the CLI manifest, controller, page imports, Strudel,
examples and runtime types at build time. Take the entire native directory.
No Node, Playwright or system FFmpeg is needed to run it. The first render
reuses a matching cached headless shell or fetches Chrome for Testing
161.0.8219.4 with curl, checks SHA-256 and extracts it with unzip on Linux
or tar on Windows. The cache lives under the selected library. Set
`AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH` to an absolute executable path to
override discovery. The tests use a headless, muted browser over a private
DevTools pipe. The page and its scripts still run in Chromium.

## Compatibility checks

Run the following with Python, Pillow, NumPy and psutil. The decoder is
independent of the encoder. On Windows use the Windows decoder and .exe paths.
The tests allocate private libraries and loopback ports.

```sh
python3 command/tests/codec-bundle.py linux out
export DECODE_FFMPEG="$PWD/out/ffmpeg"
python3 command/tests/commands.py
python3 command/tests/parity.py
python3 command/tests/legacy.py
python3 command/tests/viewers.py
python3 command/tests/slow.py
python3 command/tests/replacement.py
python3 command/tests/fonts.py
python3 command/tests/examples.py out/examples
python3 command/tests/formats.py
python3 command/tests/agents.py
python3 command/tests/remarks.py
python3 command/tests/author.py
python3 command/tests/projects.py
python3 command/tests/resume.py
python3 command/tests/checks.py out/native/automedia   # exports of a long film with flashes and clicks: pictures, length, sound in step, the cut
```

- Both systems exercised daemon, status, stop, import, stdio MCP, help and
  version. The native help adds an authoring recipe and clarifies when block
  files appear. In a blind trial with the original help, a new client produced
  an eight-second title with a Strudel score, 192 frames and AAC audio.
- All 41 localhost operations and 35 MCP tools matched on generated projects
  after replacing generated IDs, paths and ports and omitting timestamps and
  byte counts. Both engines imported each other's snapshots. These checks
  compare representative calls, not every malformed input or event timing.
  The legacy fixture checks the move from a root page to a version 3 block.
- At 0.53 s, decoded RGBA matched exactly on all 12 working examples on
  both systems. Both rejected the intentionally broken script. Ten private
  project copies also matched on Linux at 37% of their respective durations.
  No copies or images from those projects are included. In the two example
  WAV comparisons on Linux the largest delta was one signed 16-bit unit
  across 192,000 and 384,000 interleaved samples.
- On a two-second, 320×180, 12 fps motion and music fixture, decoded PNG,
  GIF and WebP matched, including alpha. MP4 RGBA RMSE was 0.19 on Linux
  and 0.36 on Windows, WebM 0.02 and 0.38 on a 0–255 scale. Alpha matched.
  WAV and MP3 both gave 96,000 samples per channel, AAC 96,256. Native
  Vorbis and Opus gave 96,000 instead of 96,832 and 96,648. Maximum audio
  RMSE over the common prefix was below 0.0008 on a ±1 scale.
- The Linux CLI integration tests ran against both entries. The Windows
  reference relay sometimes asserted in libuv on closing stdin after
  answering successfully. This happened to one of twelve in a measured run.
  All twelve native processes exited normally.

## Slow frames and live replacement

Navigation, evaluation and frame capture each allow 1,800 seconds by
default. Set `AUTOMEDIA_FRAME_TIMEOUT_SECONDS` to an integer from 1 to
86,400 before starting the daemon. This is a per-command limit. A client
waiting for validation, including the initial `startExport` call, must
allow for a full frame. The 60-second socket deadline excludes pending
jobs. A closed pipe, a detached renderer and an expired deadline have
separate diagnostics. A silent 60-second server disconnect was not
reproduced. Missing jobs and unreadable thumbnails now get explicit errors.

With two render and two export slots, a test page held capture and a
second page held validation for 63 seconds. Both returned successfully.
The other requests finished while the pages were blocked.

| Platform | 20 small PNG jobs | Killed browser detected | Cancellation | 2 s deadline |
| -------- | ----------------: | ----------------------: | -----------: | -----------: |
| Linux    |           10.88 s |                   42 ms |        23 ms |      2.024 s |
| Windows  |            9.37 s |                   43 ms |        27 ms |      2.074 s |

Three demanding WebGL stills at 0.7 s on private copies finished in
151.82, 156.29 and 348.92 seconds on Linux. The last took 158.66 seconds
to answer the initial request including validation. The first two ran
concurrently. Two further canvas stills matched exactly after setting the
same fixed-width face as the reference still path. That path selects
Monospace on Linux and Consolas on Windows. MP4 and WebM preserve the raw
browser default, as verified against the reference video farm on Linux.

Builds publish each executable by rename. On Linux a running daemon starts
the same build via `/proc/self/exe` even after a replacement. A live daemon
exported PNG and MP4 after both executable files changed inodes.

## Resource measurements

Twelve connected relays after one successful list call each. Times include
process startup, with the daemon already running. Memory is the mean per
relay in MiB. USS excludes shared pages.

| Platform and entry | Median first reply, ms |   RSS |   USS |
| ------------------ | ---------------------: | ----: | ----: |
| Linux current      |                 131.77 | 87.46 | 40.48 |
| Linux native       |                   2.31 |  4.43 |  0.42 |
| Windows current    |                 110.10 | 65.84 | 32.57 |
| Windows native     |                   9.14 |  6.04 |  0.80 |

Linux launch to first successful health check was 290 → 2 ms and daemon
RSS 169 → 3 MiB. On Windows it was 532 → 527 ms and 133 → 5 MiB. A refused
local connection can consume most of the Windows polling interval.

Linux native files total 43,690,215 bytes, including a 2,915,776-byte
executable, 31,251,648 bytes of runtime files and examples, the manifest,
codec and notices. Windows has a 2,362,368-byte executable and a larger
codec, about 46.7 MB total. These numbers exclude the matching source
archives and browser cache. As a partial baseline the Linux Node shared
library, node-av platform package and Playwright packages alone occupied
65.7, 175.2 and 19.1 MB respectively. These dependencies can be shared
with other applications. This is not a full installed studio comparison.

## MP4 size and picture quality

The software encoder uses x264 veryfast with adaptive quantization mode 3,
strength 0.25 and chroma QP offset −3. The quality setting now interpolates
both CRF and the rate ceiling. At the default 80 it selects CRF 13 and
0.265 bits per pixel per frame with a one-second buffer, subject to the
level limit and a 64 kbit/s floor. This keeps grain from consuming an
unbounded share of the output.

Two detailed Linux MP4s went from 36.372 to 14.101 MB and from 3.336 to
1.693 MB with the new settings. The shipping build produced about 14.0
and 1.7 MB. These sizes include container and any audio. For the comparison
below, all encoders received identical captured JPEGs. Sizes compare native
silent MP4 to the reference NVENC video stream without container overhead.
PSNR uses all YUV420 samples after conversion to limited-range BT.709.

| Clip            | Native / reference bytes at 80 | PSNR dB at 80, reference → native |
| --------------- | -----------------------------: | --------------------------------: |
| Detailed, long  |                          1.014 |                     45.46 → 44.91 |
| Detailed, short |                          0.991 |                     46.01 → 44.98 |
| Opener          |                          1.107 |                     58.73 → 58.72 |
| Kinetic         |                          0.991 |                     60.11 → 58.83 |

All four native files grew at each tested setting (1, 20, 40, 60, 70, 80,
90, 100). The 32 size ratios ranged from 0.835 to 1.141. Opener chroma
PSNR rose from 63.86/63.51 to 65.61/65.29 dB. Three adjacent frames
viewed at 300% showed cleaner edges on fading letters. The rate limit
cost detail on the other clips. These ratios apply to the tested Linux
NVENC path. Windows software fallback sizes can differ.

## Whole exports before MP4 rate tuning

```sh
for mode in node native; do
  python3 command/tests/gallery.py "$mode" out/gallery opener promo kinetic beat opener1080 opener4k
done
(cd command && blood build automedia.programs.frame_probe.main -o ../out/frames)
python3 command/tests/quality.py out/gallery
```

Set the absolute headless shell override for the frame probe. Run both
gallery commands with eight logical CPUs and four browsers on Linux, or
sixteen CPUs and eight browsers on Windows. The native test override
`AUTOMEDIA_FARM_WORKERS` can limit parallel capture. The default is one
browser per two CPUs, capped at sixteen and one per GiB of physical RAM.
Video seek proxies use a short keyframe interval for eligible long-GOP
sources and are confined to the render route.

Six-second opener, canvas fitted to the viewport, quality 88. Time from
startExport through completion includes validation and browser startup.
Peak RSS is a sampled sum over the process tree and counts shared pages
more than once. Linux figures are medians of three runs, Windows a single
run per engine after replacing timer polling with overlapped reads.

| Platform | Output  | Seconds current → native | Peak MiB current → native |
| -------- | ------- | -----------------------: | ------------------------: |
| Linux    | 1080p60 |            5.411 → 5.458 |             3,016 → 2,309 |
| Linux    | 4K30    |           11.010 → 9.136 |             4,083 → 3,407 |
| Windows  | 1080p60 |            4.863 → 4.272 |             3,295 → 2,412 |
| Windows  | 4K30    |            7.368 → 6.853 |             5,660 → 3,932 |

When the 1280×720 artwork stayed at its original size in one corner of a
mostly empty 4K viewport, Linux lost 6.730 → 7.818 seconds. On Windows,
the installed driver did not support the reference encoder's NVENC API.
Its software fallback produced much smaller files. At 1080p60 the file
grew from 428,069 to 1,088,209 bytes and at 4K from 740,236 to 1,810,604.
The same native settings are used on both platforms.

Original 720p gallery, same quality per row, one Linux run each. Each
triple is full-frame Y/U/V RMSE against captured JPEGs converted from
full-range BT.601 to limited BT.709, in 8-bit units. The reference default
used NVENC. The third encode is the reference forced to software.

| Clip, quality | Seconds current → native | kB current → native | Default        | Native         | Current software |
| ------------- | -----------------------: | ------------------: | -------------- | -------------- | ---------------- |
| Opener 88     |            2.514 → 2.163 |           714 → 812 | .280/.123/.125 | .278/.095/.098 | .601/.378/.403   |
| Promo 60      |            3.619 → 3.315 |           440 → 368 | .472/.436/.401 | .616/.398/.366 | 1.263/.675/.632  |
| Kinetic 60    |            2.491 → 2.863 |           680 → 587 | .419/.368/.399 | .507/.350/.391 | 1.081/.866/.978  |
| Beat 60       |            2.877 → 3.505 |       2,280 → 1,920 | .703/.370/.350 | .857/.332/.317 | 1.542/.537/.528  |

The original x264 settings used veryfast, adaptive quantization mode 3 at
strength 0.25 and chroma QP offset −3. Trials included disabling AQ,
standard AQ at low strength, animation tuning and superfast. Both chroma
planes improved on every clip. Luma error increased against NVENC on three.
The three adjacent 300% crops show cleaner coloured edges on fading type
in the opener. They do not establish that every block has disappeared.
Audio mixing currently precedes visual capture and costs time on Beat.

## Remaining differences and limits

- This is a development build. Error text and validation details can differ
  on invalid input. The daemon accepts fixed-length requests, closes each
  response except live event streams and does not accept chunked uploads.
  Job phase notifications are coarser than the reference during finalization.
- Media probing uses the pinned tool's stream descriptions and rounds some
  durations to hundredths. Supported input codecs are limited to those in
  the build script. Mix, stretch, palette selection, rate control and
  compressed output bytes can differ. Archive contents are materialized
  in memory. The 8 GiB archive limit was not stress tested.
- Snapshot, import and large file operations can occupy the single writer.
  Render jobs and leases are transient. Restart recovers library edits,
  without resuming an interrupted export. A killed worker may leave scratch
  files under the library cache.
- The tests exercise process death, ordinary concurrent clients and newly
  generated compositions. They are not an exhaustive compatibility proof
  or a release approval. The desktop window is outside this build.

## Capture probe

```sh
mkdir -p out
(cd command && blood build automedia.programs.frame_probe.main -o ../out/frames)
python3 command/tests/frames.py out/frames 5
```

## Frame stepping

18 seeks, including repeated and backwards seeks, in each case. The test
page waits for requestAnimationFrame, checks time against the frame index,
and paints an independent marker. All 72 pairs matched in decoded RGBA.
Median frames per second over five runs in alternating order, one browser,
Linux x86-64, Ryzen 9 7900X. Timed from the first seek to the last compressed
frame in memory. Excludes launching, file writes, conversion and encoding.

| Size and capture          | Current |  Pipe |
| ------------------------- | ------: | ----: |
| 1920×1080 JPEG            |   29.66 | 37.50 |
| 1920×1080 transparent PNG |   31.86 | 47.76 |
| 3840×2160 JPEG            |    8.89 | 10.73 |
| 3840×2160 transparent PNG |   10.43 | 13.67 |

An earlier run with two extra compositor draws on every page lost at 4K
JPEG (8.32 vs 8.50 fps). These draws now run only for documents containing
video. The fixture covers fading type. It does not measure a video seek,
a saturated farm or a real export. On Windows x86-64 the same Blood probe
captured four 800×600 transparent frames, including a backwards seek.
The last marker read (6,128,239,128) for frame 5 and the outer corner was clear.

## Encoding

```sh
(cd command && blood build automedia.programs.codec_probe.main -o ../out/encode)
python3 command/tests/rate.py out/encode out/codecs/linux/ffmpeg
python3 command/tests/codec-bundle.py linux out
bash command/build-codecs linux out/codecs
DECODE_FFMPEG="$PWD/out/ffmpeg" python3 command/tests/codecs.py out/frames out/encode out/codecs/linux/ffmpeg out
```

The command starts a separate program beside itself and streams frames
over stdin. The general-purpose FFmpeg executable from the imageio-ffmpeg
archive is an independent reference decoder in the tests only. Build the
smaller encoder on x86-64 Linux with GCC, NASM, pkg-config, make, tar, curl
and sha256sum. For Windows use the same command with `windows` and install
the MinGW-w64 cross compiler. Both builds passed the eight-format check.

| Target       | Test decoder (bytes) | Private FFmpeg 8.1.2 (bytes) |
| ------------ | -------------------: | ---------------------------: |
| Linux x86-64 |           79,826,272 |                    9,267,008 |
| Windows x64  |           87,638,016 |                   12,829,696 |

The codec program reports GPL v2 or later with x264 enabled. It depends
only on system libraries. It has no networking, player or ffprobe. The build
script lists the selected codecs, containers and filters. The generated
`notices/ffmpeg/config_components.h` also lists implicit dependencies.
Keep the entire notices directory and the matching `codec-source.tar.gz`
with each build for distribution. The archive contains all upstream
tarballs, their checksums and the build script. After unpacking in a fresh
directory run `bash build-codecs linux .` or `bash build-codecs windows .`.
No binaries or source archives are checked in.

| File | Implementation                     | Tradeoff                                                                                                          |
| ---- | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| PNG  | Chromium PNG                       | Lossless, including alpha. One screenshot, no codec process.                                                      |
| GIF  | FFmpeg palettegen, paletteuse, GIF | Per-frame palettes cost CPU. Alpha threshold 128. Colours can differ from modern-gif.                             |
| WebP | libwebp (BSD)                      | Lossless BGRA. Full replacement frames use more bytes than deltas. Blood sets frame delays and disables blending. |
| MP4  | x264 (GPL), FFmpeg AAC             | Software CPU time and larger files for cleaner fades. No GPU fallback.                                            |
| WebM | libvpx VP9 (BSD), libopus (BSD)    | CPU encoding. Alpha adds another plane.                                                                           |
| MP3  | LAME (LGPL)                        | Lossy. Bitrate rounded to a supported MP3 rate.                                                                   |
| WAV  | FFmpeg stereo PCM s16              | Uncompressed, 192,000 audio bytes per second.                                                                     |
| OGG  | libvorbis (BSD)                    | Variable bitrate. Quality 1–100 maps to Vorbis quality 0–10.                                                      |

At 960×540, 30 fps, one second and quality 80 on Linux, all 30 WebP frames
matched the source pixels and GIF alpha masks matched thresholded PNGs.
Both had the intended 1,000 ms total and individual delays. Decoding WebM
with libvpx preserved the clear and half-alpha markers. The 48 kHz stereo
click peaked at sample 38 or 39 in every audio stream. WAV, MP3 and WebM
decoded to 48,000 samples per channel. Ogg decoded to 47,872 and MP4 to
48,128. This comparison measures codec delay and padding, not mix parity.
Windows also encoded all formats, decoded the video and audio outputs, checked
VP9 alpha, and counted WebP animation frames.

The original synthetic comparison produced `out/fades.png` with enlarged crops from frames
4, 13 and 26. Luma RMSE against the source JPEG over the type area across
all 30 frames was 0.908 for the current NVENC path, 1.965 for the current
software path and 1.024 for the new software settings. Worst frame RMSE
was 1.083, 3.154 and 1.459 respectively. The current software encode showed
noise in the bright letters. With adaptive quantization off and CRF 14 at
quality 80 the letters looked cleaner. The test MP4 grew from 22,104 bytes
at CRF 20 to 55,609 bytes with audio. This synthetic example did not reproduce
a clear NVENC defect. Those early settings were superseded by the gallery trials above.

## Concurrent edits

```sh
(cd command && blood build automedia.programs.server_probe.main -o ../out/server)
python3 command/tests/library.py out/server
```

One daemon owns an advisory library lock. It checks an etag before staging
file contents, composition metadata and activity together. The last durable
write in the staging directory publishes a replay plan. Reopening discards
an unpublished edit or finishes the renames before clients can read. Claims
live in memory. Events follow the commit. This covers process termination,
not power loss, external editors, or a second implementation that ignores the
lock. The test uses a disposable library and the OS picks the loopback port.

On both Linux and Windows 24 concurrent clients won exactly one lease and
one write per round over eight rounds, 8 successes out of 192 attempts.
The listener got 11 events in order. Nine activity entries excluded the two
presence changes. A second daemon refused the library. On each system 24
kills during staging and publication yielded 18 old and six new revisions.
After each restart metadata, history, order, file and revision agreed.
