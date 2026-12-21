#!/usr/bin/env python3
"""Media of the stairs-from-flat-ground project page (paper of super-blink-mimic-paper: "From Flat-Ground
Recordings to Stair Climbing"), built from the paper, the simulation videos and the GoPro videos of the real R1.

    python3 stairs-from-flat-ground/make_media.py                 # builds what is missing
    python3 stairs-from-flat-ground/make_media.py --force         # rebuilds everything
    python3 stairs-from-flat-ground/make_media.py --paper <dir> --sim <dir> --robot <dir>

--paper  paper/ folder of super-blink-mimic-paper (figures/workshop/*, figures/*.pdf)
--sim    folder of the simulation videos (logs/extend_mimic/videos_2026-12-18 of super-blink-mimic)
--robot  folder of the GoPro videos of the R1 on the stairs, policy v69 (R1_stairs_v69)

Figures: PDF figures of the paper rendered to PNG (curriculum: only its bottom row, as in the paper).
Simulation clips: the internal labels (run names, French) are covered and replaced.
Robot clips: cut (times below, in seconds of the GoPro file), cropped on the staircase and re-encoded without sound;
only the afternoon sessions of 2026-12-18 are used (final policies, iteration 7000). A source "mosaic:<name>" is a
clip of static/videos/mosaic/ (built by make_mosaic.py, faces blurred in its clips with people: run it first); the GoPro cuts are NOT blurred,
their crops keep the operators out of the frame. Check the result if the pages are made public.
Project page simulation videos (--simpage, project_page_videos of super-blink-mimic): re-encoded with English labels.
Needs ffmpeg (with drawtext) and pdftoppm (poppler-utils).
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMG = HERE / "static" / "images"
VID = HERE / "static" / "videos"
FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

# name: (pdf in paper/figures, crop in pt (x, y from the top, w, h) or None)
FIGURES = {
    "augddr": ("workshop/augddr.pdf", None),
    "curriculum": ("workshop/curriculum.pdf", (0, 118.28, 515.52, 76.0)),  # bottom row (viewport 0 0 515 76 of the paper)
    "training_time": ("workshop/training_time.pdf", None),
    "gait": ("workshop/gait.pdf", None),
}
PHOTOS = {"teaser_real.jpg": "workshop/teaser_real.jpg"}

# Robot clips. name: (file, start, end, crop w:h:x:y or None, speed)
# Left side of the staircase: four 15 cm steps; right side: six 10 cm steps.
C_WIDE = "1600:900:320:60"
ROBOT = {
    "up15_down10": ("mosaic:gx012002_up_and_down", 0.0, None, None, 1),  # up the 15 cm steps, down the 10 cm steps
    "up10_down15": ("GX012000.MP4", 161.0, 185.0, C_WIDE, 1),   # seed 2: up the 10 cm steps, down the 15 cm steps
    "backward": ("mosaic:gx012006_backward", 0.0, None, None, 1),  # seed 3: down the 15 cm steps backward (cut and zoomed)
    "sideways_down": ("mosaic:gx012006_sideway_2", 0.0, None, None, 1),     # seed 3: down the 10 cm steps sideways
    "sideways_attempt": ("mosaic:gx012006_sideway_1", 0.0, None, None, 1),  # seed 3: sideways on the 15 cm steps, no climb
}
# Project page simulation videos (1920x1080, no text). name: (file, list of (x, y, label) in source pixels)
_Q = [(0, 0), (960, 0), (0, 540), (960, 540)]
_N = [(640 * (k % 3), 360 * (k // 3)) for k in range(9)]
SIMPAGE = {
    "train_grid": ("training/grid_orbit.mp4", []),
    "evolution_up": ("evolution/chase_stairs_up_level6_mosaic.mp4",
                     [(x + 20, y + 20, f"{n} iterations") for (x, y), n in zip(_Q, [500, 1500, 3000, 7000])]),
    "evolution_down": ("evolution/chase_stairs_down_level6_mosaic.mp4",
                       [(x + 20, y + 20, f"{n} iterations") for (x, y), n in zip(_Q, [500, 1500, 3000, 7000])]),
    "tracking": ("tracking/mosaic_3x3.mp4",
                 [(x + 14, y + 14, t) for (x, y), t in zip(_N, [
                     "Stairs up, forward", "Stairs up, sideways", "Stairs up, backward",
                     "Stairs down, forward", "Stairs down, backward", "Block",
                     "Single step", "Flat, turning", "Flat, dynamic"])]),
    "ladder_stairs_up": ("curriculum/ladder_stairs_up.mp4", [(24, 24, "Stairs up, levels 0 to 9: 2 to 22 cm")]),
    "ladder_stairs_down": ("curriculum/ladder_stairs_down.mp4", [(24, 24, "Stairs down, levels 0 to 9: 2 to 22 cm")]),
    "ladder_crate": ("curriculum/ladder_crate.mp4", [(24, 24, "Crate, levels 0 to 9: 5 to 35 cm")]),
    "ladder_blocks": ("curriculum/ladder_blocks.mp4", [(24, 24, "Random blocks, levels 0 to 9: 5 to 35 cm")]),
    "ladder_bar": ("curriculum/ladder_bar.mp4", [(24, 24, "Bar, levels 0 to 9: 3 to 20 cm")]),
    "ladder_gap": ("curriculum/ladder_gap.mp4", [(24, 24, "Gap, levels 0 to 9: 5 to 35 cm")]),
}

# Simulation clips. name: (file, list of (x, y, w, h) label boxes to cover, list of (x, y, text) labels)
SIM = {
    "sim_ours": ("v69_methode_s2.mp4", [(0, 0, 1440, 72)],
                 [(14, 18, "Up, 0.35 m/s"), (494, 18, "Up, 0.6 m/s"), (974, 18, "Down, 0.5 m/s")]),
    "cmp_geometric": ("v69_vs_v74_s0_16cm.mp4", [(0, 0, 1280, 50), (0, 420, 1280, 50)],
                      [(12, 12, "Ours (DDR), up"), (652, 12, "Geometric retargeting, up"),
                       (12, 432, "Ours (DDR), down"), (652, 432, "Geometric retargeting, down")]),
    "sim_gait": ("v69_vs_v72_s2_16cm.mp4", [(0, 0, 1280, 50), (0, 420, 1280, 50)],
                 [(12, 12, "Ours, up"), (652, 12, "Decoder also trained by velocity, up"),
                  (12, 432, "Ours, down"), (652, 432, "Decoder also trained by velocity, down")]),
}
# Filters applied before the labels. sim_gait: from 7.68 s the source is slowed down x0.5 by doubling each frame
# (12.5 images/s, jerky): keep one frame out of two there, so the whole clip plays in real time.
# Both: delogo removes the speed indicator ("x1", "x0.5") of the source, bottom right.
_SPEED = "delogo=x=1135:y=798:w=80:h=38"
SIM_PRE = {"sim_gait": "select='lt(n\\,192)+not(mod(n\\,2))',setpts=N/25/TB," + _SPEED,
           "cmp_geometric": _SPEED}

# Ablation comparisons: ours (top row) against a variant (bottom row), same seed, commands and 16 cm steps.
# name: (variant file, label of the variant)
COMPARE = {
    "cmp_no_terrain": ("v70_plat_seul_s2.mp4", "No motions on terrain"),
    "cmp_no_terrain_velocity": ("v71_plat_degele_s2.mp4", "No motions on terrain, decoder also trained by velocity"),
    "cmp_velocity": ("v72_complet_degele_s2.mp4", "Decoder also trained by velocity"),
    "cmp_kit": ("v73_escaliers_KIT_s2.mp4", "Recorded stairs (KIT) instead of generated ones"),
}
OURS = "v69_methode_s2.mp4"
PANELS = ["up, 0.35 m/s", "up, 0.6 m/s", "down, 0.5 m/s"]
ENC = ["-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]


def run(cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def esc(text):
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def text(x, y, s, size=28, box=True):
    font = f"fontfile={FONT}:" if Path(FONT).exists() else ""
    b = ":box=1:boxcolor=black@0.55:boxborderw=12" if box else ""
    return f"drawtext={font}text='{esc(s)}':x={x}:y={y}:fontsize={size}:fontcolor=white{b}"


def robot_filter(crop, speed, caption=None):
    f = []
    if crop:
        f.append(f"crop={crop}")
    f.append("scale=1280:720,setsar=1,fps=30")
    if speed != 1:
        f.append(f"setpts=PTS/{speed}")
    if caption:
        f.append(text(28, 28, caption, size=30))  # top left: the player controls hide the bottom
    return ",".join(f)


def robot_src(robot_dir, src):
    if src.startswith("mosaic:"):
        return VID / "mosaic" / f"{src[7:]}_hd.mp4"
    return robot_dir / src


def cut(src, t0, t1, vf, out, crf=27):
    dur = ["-t", round(t1 - t0, 2)] if t1 else []
    run(["ffmpeg", "-v", "error", "-y", "-ss", t0, *dur, "-i", src, "-map", "0:v:0", "-an", "-vf", vf, *ENC, "-crf", crf, out])


def poster(video, out, t):
    run(["ffmpeg", "-v", "error", "-y", "-ss", t, "-i", video, "-frames:v", 1, "-q:v", 3, out])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--paper", type=Path, default=HERE.parents[1] / "super-blink-mimic-paper" / "paper")
    ap.add_argument("--sim", type=Path, default=HERE.parents[1] / "super-blink-mimic" / "logs" / "extend_mimic" / "videos_2026-12-18")
    ap.add_argument("--robot", type=Path, default=Path.home() / "Videos" / "R1_stairs_v69")
    ap.add_argument("--simpage", type=Path, default=HERE.parents[1] / "super-blink-mimic" / "logs" / "extend_mimic" / "project_page_videos")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    IMG.mkdir(parents=True, exist_ok=True)
    VID.mkdir(parents=True, exist_ok=True)

    def todo(p):
        return a.force or not p.exists()

    fig = a.paper / "figures"
    for name, (pdf, crop) in FIGURES.items():
        out = IMG / f"{name}.png"
        if todo(out):
            dpi = 220
            opt = []
            if crop:
                s = dpi / 72
                opt = ["-x", round(crop[0] * s), "-y", round(crop[1] * s), "-W", round(crop[2] * s), "-H", round(crop[3] * s)]
            run(["pdftoppm", "-png", "-r", dpi, "-singlefile", *opt, fig / pdf, out.with_suffix("")])
            print(out.name)
    for name, src in PHOTOS.items():
        out = IMG / name
        if todo(out):
            shutil.copy(fig / src, out)
            print(out.name)

    for name, (src, t0, t1, crop, speed) in ROBOT.items():
        out = VID / f"{name}.mp4"
        if todo(out):
            cut(robot_src(a.robot, src), t0, t1, robot_filter(crop, speed), out)
            poster(out, VID / f"{name}.jpg", 1.0)
            print(out.name)

    for name, (src, boxes, labels) in SIM.items():
        out = VID / f"{name}.mp4"
        if todo(out):
            f = [SIM_PRE[name]] if name in SIM_PRE else []
            f += [f"drawbox=x={x}:y={y}:w={w}:h={h}:color=black:t=fill" for x, y, w, h in boxes]
            f += [text(x, y, s, size=26, box=False) for x, y, s in labels]
            f.append("scale=1280:-2")
            cut(a.sim / src, 0, None, ",".join(f), out, crf=26)
            poster(out, VID / f"{name}.jpg", 2.0)
            print(out.name)

    for name, (src, labels) in SIMPAGE.items():
        out = VID / f"{name}.mp4"
        if todo(out) and (a.simpage / src).exists():
            f = [text(x, y, t, size=34) for x, y, t in labels] + ["scale=1280:-2,fps=25"]
            cut(a.simpage / src, 0, None, ",".join(f), out, crf=28)
            poster(out, VID / f"{name}.jpg", 3.0)
            print(out.name)

    for name, (src, label) in COMPARE.items():
        out = VID / f"{name}.mp4"
        if todo(out):
            compare(a.sim / OURS, a.sim / src, label, out)
            poster(out, VID / f"{name}.jpg", 2.5)
            print(out.name)


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout)


def compare(ours, variant, label, out):
    """Ours above the variant; the shorter clip holds its last frame. Labels: row name and panel."""
    d = max(duration(ours), duration(variant))

    def row(i, name, color):
        f = [f"[{i}:v]drawbox=x=0:y=0:w=1440:h=72:color=black:t=fill"]
        f += [text(14 + 480 * k, 14, f"{name}", size=22, box=False).replace("fontcolor=white", f"fontcolor={color}")
              for k in range(3) if k == 0]
        f += [text(14 + 480 * k, 44, p, size=20, box=False) for k, p in enumerate(PANELS)]
        f.append(f"tpad=stop_mode=clone:stop_duration={d}[r{i}]")
        return ",".join(f)

    graph = ";".join([row(0, "Ours", "0x5fd68f"), row(1, label, "0xffb3a7"),
                      "[r0][r1]vstack,scale=1280:-2[v]"])
    run(["ffmpeg", "-v", "error", "-y", "-i", ours, "-i", variant, "-filter_complex", graph, "-map", "[v]",
         "-t", round(d, 2), "-an", *ENC, "-crf", 26, out])


if __name__ == "__main__":
    main()
