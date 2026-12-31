# Three.js renderer

A second way to draw the film's pictures: the same models, camera path, lamps and rain streaks, drawn with Three.js in a headless browser instead of Cycles. The grade and lens effects are still `work/video.py`.

It is a look-alike, not a copy. Materials, lighting, haze, motion blur and reflections are written again in `index.html`. There are no true shadows or bounced light, gravel stones are simpler, and puddles look more like mirrors.

## Run it

You need Python 3.13, Node 18 or newer and ffmpeg. Run from the repository root.

```bash
python -m venv .venv && source .venv/bin/activate
pip install bpy==5.3.0 -r requirements.txt

cd threejs && npm install && npx playwright install chromium && cd ..

python threejs/export.py 60 149          # build the scene and save what the camera sees to work/film/scene/
node threejs/render.js                   # draw it into work/film/threejs/
python work/video.py threejs night-train-threejs.mp4 60 149 1
```

On a 4-core machine without a graphics card, 90 pictures took about 6 minutes with three `render.js` processes side by side, each given a third of the pictures (`node threejs/render.js 60 89`, and so on). Set `GPU=1` to try a graphics card; that has not been tested.

The export holds only what the camera sees in the chosen range, so export again after changing it. Frames 60 to 149 are the range that was compared with the Cycles render.

## Sample

`night-train-3s-threejs.mp4` shows frames 60 to 149 drawn with this renderer. 3 s, no sound. Film and scene by Lenny Enderle ([lennystepn-hue/night-train](https://github.com/lennystepn-hue/night-train)).
