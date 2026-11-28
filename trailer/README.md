# Trailer: The Sericum Via I

`Sericum-Via-1-trailer.mp4` is the finished YouTube trailer (1920x1080, 30 fps, H.264 + AAC, BT.709, about 70 s).

Everything on screen is the real game in `../site/`, played by a script that clicks the game's own links.
The overlays (headlines, the live stats panel read from the game text, quests, achievements, journey bar,
score count-up, title and end cards) are drawn by the stage page on top of the game.

The music is original, synthesised from scratch in `music.py` with numpy (no samples, no third-party music):
8-bit chiptune in D Hijaz (square lead, triangle bass, noise drums). Sound effects are placed at the real event times logged during recording.

## Files

- `stage.html`: the 1280x720 trailer stage (rendered at 1.5x = 1920x1080). Loads `sv1.js` / `sv1.css`.
- `sv1.js`: theme builders and the timeline (seconds), one line per step.
- `sv1.css`: the look.
- `record.mjs`: records the stage with Chrome's screencast and writes the frames, the events and the silent video.
- `encode.py`: aligns the frames to the stage clock (magenta sync flash) and encodes the video.
- `music.py`: writes the soundtrack for `sv1` from the events file.
- `serve.py`: local static server (threaded, large backlog) for recording.

## Rebuild

Needs Google Chrome, Node with `playwright-core`, Python 3 with numpy and Pillow, and an ffmpeg build with libx264
(for example from the `imageio-ffmpeg` package).

```bash
python3 trailer/serve.py .
```

```bash
node trailer/record.mjs sv1 out /path/to/ffmpeg
```

```bash
python3 trailer/music.py sv1 out/sv1-events.json out/sv1-music.wav
```

```bash
ffmpeg -i out/sv1-video.mp4 -i out/sv1-music.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -movflags +faststart Sericum-Via-1-trailer.mp4
```

Run them from the repository root. `record.mjs` and `encode.py` must sit in the same folder, and `playwright-core`
must be resolvable from there.
