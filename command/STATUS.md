# Native engine experiments

The shipping engine and the command's default entry still use Node. Build the
capture experiment from this checkout with Blood 0.0.28. Install the project's
locked dependencies for the reference run, and Pillow for pixel comparisons.
Set AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH to the absolute path of Chrome Headless
Shell 161.0.8219.4. The test takes a private pipe to the shell. The reference
uses the project's existing frame farm and its own ephemeral port.

```sh
mkdir -p out
(cd command && blood build automedia.frame_probe.main -o ../out/frames)
python3 command/tests/frames.py out/frames 5
```

## Frame stepping

18 seeks, including repeated and backwards seeks, in each case. The test
page waits for requestAnimationFrame, checks time against the frame index,
and paints an independent marker. All 72 pairs matched in decoded RGBA.
Median frames per second over five runs in alternating order, one browser,
Linux x86-64, Ryzen 9 7900X. Timed from the first seek to the last compressed
frame in memory. Excludes launching, file writes, conversion and encoding.

| Size and capture | Current | Pipe |
|---|---:|---:|
| 1920×1080 JPEG | 29.66 | 37.50 |
| 1920×1080 transparent PNG | 31.86 | 47.76 |
| 3840×2160 JPEG | 8.89 | 10.73 |
| 3840×2160 transparent PNG | 10.43 | 13.67 |

An earlier run with two extra compositor draws on every page lost at 4K
JPEG (8.32 vs 8.50 fps). These draws now run only for documents containing
video. The fixture covers fading type. It does not measure a video seek,
a saturated farm or a real export. On Windows x86-64 the same Blood probe
captured four 800×600 transparent frames, including a backwards seek.
The last marker read (6,128,239,128) for frame 5 and the outer corner was clear.


## Encoding

```sh
(cd command && blood build automedia.codec_probe.main -o ../out/encode)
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

| Target | Test decoder (bytes) | Private FFmpeg 8.1.2 (bytes) |
|---|---:|---:|
| Linux x86-64 | 79,826,272 | 9,267,008 |
| Windows x64 | 87,638,016 | 12,829,696 |

The codec program reports GPL v2 or later with x264 enabled. It depends
only on system libraries. It has no networking, player or ffprobe. The build
script lists the selected codecs, containers and filters. The generated
`notices/ffmpeg/config_components.h` also lists implicit dependencies.
Keep the entire notices directory and the matching `codec-source.tar.gz`
with each build for distribution. The archive contains all upstream
tarballs, their checksums and the build script. After unpacking in a fresh
directory run `bash build-codecs linux .` or `bash build-codecs windows .`.
No binaries or source archives are checked in.

| File | Implementation | Tradeoff |
|---|---|---|
| PNG | Chromium PNG | Lossless, including alpha. One screenshot, no codec process. |
| GIF | FFmpeg palettegen, paletteuse, GIF | Per-frame palettes cost CPU. Alpha threshold 128. Colours can differ from modern-gif. |
| WebP | libwebp (BSD) | Lossless BGRA. Full replacement frames use more bytes than deltas. Blood sets frame delays and disables blending. |
| MP4 | x264 (GPL), FFmpeg AAC | Software CPU time and larger files for cleaner fades. No GPU fallback. |
| WebM | libvpx VP9 (BSD), libopus (BSD) | CPU encoding. Alpha adds another plane. |
| MP3 | LAME (LGPL) | Lossy. Bitrate rounded to a supported MP3 rate. |
| WAV | FFmpeg stereo PCM s16 | Uncompressed, 192,000 audio bytes per second. |
| OGG | libvorbis (BSD) | Variable bitrate. Quality 1–100 maps to Vorbis quality 0–10. |

At 960×540, 30 fps, one second and quality 80 on Linux, all 30 WebP frames
matched the source pixels and GIF alpha masks matched thresholded PNGs.
Both had the intended 1,000 ms total and individual delays. Decoding WebM
with libvpx preserved the clear and half-alpha markers. The 48 kHz stereo
click peaked at sample 38 or 39 in every audio stream. WAV, MP3 and WebM
decoded to 48,000 samples per channel. Ogg decoded to 47,872 and MP4 to
48,128. This comparison measures codec delay and padding, not mix parity.
Windows also encoded all formats, decoded the video and audio outputs, checked
VP9 alpha, and counted WebP animation frames.

The comparison produces `out/fades.png` with enlarged crops from frames
4, 13 and 26. Luma RMSE against the source JPEG over the type area across
all 30 frames was 0.908 for the current NVENC path, 1.965 for the current
software path and 1.024 for the new software settings. Worst frame RMSE
was 1.083, 3.154 and 1.459 respectively. The current software encode showed
noise in the bright letters. With adaptive quantization off and CRF 14 at
quality 80 the letters looked cleaner. The test MP4 grew from 22,104 bytes
at CRF 20 to 55,609 bytes with audio. This synthetic example did not reproduce
a clear NVENC defect. A real failing composition still needs checking.

## Concurrent edits

```sh
(cd command && blood build automedia.server_probe.main -o ../out/server)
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
