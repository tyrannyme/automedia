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

