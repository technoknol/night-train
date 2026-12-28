# night train

**A racing drone chases a freight train through a container port, at night, in the rain. Then it crashes, and the train rolls over the camera.** One take, 45 seconds. No camera, no drone, no footage, no image or video model. Every picture is computed from the code in this repository.

<p align="center">
  <img src="docs/preview.webp" width="400" alt="Moving preview: the chase along the train, through the gap, through an open container, under a wagon, the crash">
</p>

<p align="center"><a href="https://github.com/lennystepn-hue/night-train/releases/latest"><b>Watch the full film with sound</b></a></p>

| | | | |
|---|---|---|---|
| ![The chase](docs/1-chase.jpg) | ![A container](docs/2-container.jpg) | ![Through the gap](docs/3-gap.jpg) | ![Over the roofs](docs/4-roof.jpg) |
| ![Through an open container](docs/5-through.jpg) | ![Under a wagon](docs/6-under.jpg) | ![In the gravel](docs/7-gravel.jpg) | ![The signal dies](docs/8-signal.jpg) |

Written by Claude Opus 5.6 in Claude Code, directed by [Lenny Enderle](https://github.com/lennystepn-hue).

## How it works

| File | What it does |
|---|---|
| `work/path.py` | The flight. The lean of the drone comes from physics: thrust carries the weight, beats the drag and makes the turn. Writes `path.json`. |
| `blend/kit.py` | The port, piece by piece: containers with dents and rust, wagons, wheels, track, gravel, cranes, rain, splashes, the wreck. |
| `blend/port.py` | Shipping lines (all invented), lamps, masts, stacks and sky. |
| `blend/mat.py` | A short way to write Blender materials. |
| `blend/flight.py` | Puts it together and renders picture by picture as linear light. |
| `work/video.py` | The small cheap camera: wide lens, drops on the glass, glare, noise, exposure that comes a little late, and the video link that dies. |
| `work/sound.py` | What the microphone hears along the flown path: motors that follow the thrust, axles that sound when they are seen, rain on a tin roof, the crash. |
| `work/sfx.py` | Fetches the raw sounds from ElevenLabs. They are not part of this repository. |
| `work/decals.py` | Paints the lettering of the containers (uses Windows fonts; the result `decals.png` is included). |

## Render it yourself

You need [Blender 5.3](https://www.blender.org/download/), Python 3.12 and ffmpeg. A graphics card is used if there is one.

**A first picture**, small and fast. It takes about 15 seconds even on a laptop without a graphics card:

```bash
blender -b --factory-startup -P blend/flight.py -- 60 60 1 16 40 test
pip install -r requirements.txt
python work/sheet.py test 6 1 1
```

The numbers are: first picture, last picture, step, samples, percent of 1080 x 1350, folder. The sheet lands in `work/test.jpg`.

**The whole film**, 1350 pictures at 80 samples. Pictures that exist are skipped, so you can stop and go on:

```bash
blender -b --factory-startup -P blend/flight.py -- 0 1349 1 80 100 film
python work/video.py film film.mp4 0 1349 1
```

**In the cloud** at [modal.com](https://modal.com). This costs money. Ours took 15 minutes on 10 graphics cards and cost 7 dollars:

```bash
pip install modal && modal setup
python -m modal run cloud/app.py::film
python -m modal volume get night-train film1.mp4
```

**Sound**, if you want it (needs `ELEVENLABS_API_KEY`, about 0.30 dollars):

```bash
cd work && python sfx.py && python sound.py && cd ..
ffmpeg -i film.mp4 -i work/sound.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-14:TP=-1 -c:a aac -b:a 256k night-train.mp4
```

## Good to know

- `blend/kit.py` and `blend/port.py` are run inside the namespace of `flight.py`. That is not how you would build a library, but it kept one film in few files.
- The code was written fast, for one film, and then laid out by a formatter. It is meant to be read, taken apart and reused.

## License

The code is under the [MIT license](LICENSE). The film, the pictures and the sound are © 2026 Lenny Enderle: share them if you like, with credit.
