# Robot Motion — project pages

Static pages (no build step) of the research projects of this repository, meant for GitHub Pages. A repository has a single Pages site, so the site is a generic root (`index.html`, the list of projects) with one folder per project:

```
website/
  index.html            list of the projects (one card per project)
  static/               style of the list
  .nojekyll
  ddr/                  Direct Dynamic Retargeting for Humanoid Imitation Learning from Videos
    index.html
    static/
    make_media.py
  bolt/                 Constrained Reinforcement Learning for Unstable Point-Feet Bipedal Locomotion Applied to the Bolt Robot
    index.html          merged from Gepetto/BoltLocomotion, in the format of ddr/ (same stylesheet, blue accent)
    static/
  certified-sysid/      Certified Exciting Trajectories to Identify the Limbs of a Full-Size Humanoid for Sim-to-Real Imitation
    index.html          format of ddr/ (same stylesheet and scripts)
    static/
    make_media.py
  stairs-from-flat-ground/  From Flat-Ground Recordings to Stair Climbing: Fast Humanoid Training through a World Model
    index.html          format of ddr/ (same stylesheet and scripts)
    static/
    make_media.py
    make_mosaic.py      background and gallery clips, faces blurred
```

Open `index.html` in a browser, or serve the folder:

```
cd website && python3 -m http.server 8000     # http://localhost:8000
```

## Adding a project

1. Create a folder, e.g. `website/<project>/`, with its own `index.html` and `static/` (every path in the page is relative, so the folder can be moved).
2. Add a card to `website/index.html` (copy the existing `<article class="project">` block) pointing to `<project>/index.html` (the explicit file name also works when the pages are opened from the disk, without a server).
3. In the project page, a link `<a href="../index.html">` brings back to the list (see `ddr/index.html`).

## Publishing (GitHub Pages)

Push the content of `website/` as the root of the published branch (or publish this folder), and enable Pages on that branch. With the repository `robot-motion`, the pages are then at `https://<owner>.github.io/robot-motion/` (list), `…/robot-motion/ddr/`, `…/robot-motion/bolt/`, `…/robot-motion/certified-sysid/` and `…/robot-motion/stairs-from-flat-ground/`.

Before making the pages public:
- the pages show the names of the authors and the non-anonymous video: keep the repository private until the decision if the review requires anonymity;
- remove the `<meta name="robots" content="noindex">` line of `index.html` and of each project page to let search engines index them.

## DDR project page (`ddr/`)

Links of the buttons: edit `ddr/static/js/links.js` (a button with an empty link stays greyed out).

Media: `ddr/static/images` and `ddr/static/videos` are generated from the paper and from the supplementary video, from the root of the repository:

```
python3 website/ddr/make_media.py            # builds what is missing
python3 website/ddr/make_media.py --force    # rebuilds everything
```

- Figures: PDF figures of the paper rendered to PNG.
- Overview video: `videos/supplementary_video_nobg.mp4` (non-anonymous, only the faces blurred; built with `python3 scripts/make_video.py --no-bg-blur`), re-encoded for the web.
- Comparison and sim-to-real clips: shots of the video.
- Hardware clips: cut, zoomed and mirrored as in the video (`videos/sync.json`, set with `scripts/sync_tool.py`), with faces blurred.

Run it again after the final video, to refresh the clips.

## Certified SysId project page (`certified-sysid/`)

Paper (preprint) and code: the `robot_identification` repository. Links of the buttons: `certified-sysid/static/js/links.js`.
Media from the paper figures and the supplementary video of that repository (`videos/supplementary_video.mp4`, built by its `scripts/make_video.py`):

```
python3 certified-sysid/make_media.py                 # builds what is missing (--repo <path>: robot_identification, default ../robot_identification)
python3 certified-sysid/make_media.py --force         # rebuilds everything, e.g. after a new video (clip times in CLIPS)
```

## Stairs from Flat Ground project page (`stairs-from-flat-ground/`)

Paper: `paper/workshop.tex` of `super-blink-mimic-paper`. Links of the buttons: `stairs-from-flat-ground/static/js/links.js`.
Media from the paper figures, the simulation videos of `super-blink-mimic` (`logs/extend_mimic/videos_2026-12-18`) and the GoPro videos of the R1 (`R1_stairs_v69`):

```
python3 stairs-from-flat-ground/make_media.py --paper <paper dir> --sim <sim videos dir> --robot <R1_stairs_v69 dir> --simpage <project_page_videos dir>   # builds what is missing
python3 stairs-from-flat-ground/make_media.py --force ...                                                             # rebuilds everything (clip times and crops in ROBOT)
```

`--simpage`: `logs/extend_mimic/project_page_videos` of `super-blink-mimic` (training grid, curriculum, evolution over training, tracking), relabelled in English.
Only the afternoon sessions (final policies) are used. Most robot clips come from the clips of `static/videos/mosaic/` (run `make_mosaic.py` first); the `GX012000` cuts are not blurred: check them before making the page public.

The comparisons of the ablation section (`cmp_*`) put ours (top row) above each variant (bottom row); the runs are in `COMPARE` of `make_media.py`.

Hero background and gallery (`static/videos/mosaic/`): the sorted clips of `R1_stairs_v69/sorted`, cropped on the right, with the faces blurred (OpenCV YuNet detector, model `face_detection_yunet_2023mar.onnx` of opencv_zoo; `pip install opencv-python-headless numpy`):

```
python3 stairs-from-flat-ground/make_mosaic.py --model <yunet.onnx> --preview <dir>   # builds what is missing, writes contact sheets to check
python3 stairs-from-flat-ground/make_mosaic.py --model <yunet.onnx> --force           # rebuilds everything
```

Check the contact sheets: add a box in `MANUAL` for a missed face, list in `NO_BLUR` a clip with nobody in it (the detector then only blurs the robot), and in `EXCLUDE` a clip to leave out.

## License

These pages are licensed under a [Creative Commons Attribution-ShareAlike 4.0 International License](http://creativecommons.org/licenses/by-sa/4.0/). Template from [Nerfies](https://nerfies.github.io/) and [Constraints-as-Terminations](https://constraints-as-terminations.github.io/).
