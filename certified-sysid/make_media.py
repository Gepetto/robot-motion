#!/usr/bin/env python3
"""Media of the certified-sysid project page, built from the paper and the supplementary video of the
robot_identification repository.

    python3 certified-sysid/make_media.py                       # builds what is missing
    python3 certified-sysid/make_media.py --force               # rebuilds everything
    python3 certified-sysid/make_media.py --repo <path>         # robot_identification checkout (default: ../robot_identification)

Figures: PDF figures of the paper (paper/figures) rendered to PNG; photos of the setup copied.
Videos: the supplementary video (videos/supplementary_video.mp4, git-ignored there: build it with scripts/make_video.py)
re-encoded for the web, plus clips cut from it (times below, in seconds of the video). Rerun after a new video.
Needs ffmpeg and pdftoppm (poppler-utils).
"""
import argparse
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMG = HERE / "static" / "images"
VID = HERE / "static" / "videos"

FIGURES = ["f_method", "f_scene", "f_certzone", "f_model", "f_cross", "f_motion"]
PHOTOS = ["f_setup_a.jpg", "f_setup_b.jpg"]
# clip name: (start, end) in the supplementary video [s]; check them with a contact sheet after a new video
CLIPS = {
    "trajectories": (52.5, 64.5),   # trajectories played on the robot, torso anchored (ours / Fourier log det / IDTD, arm / legs)
    "prediction": (65.3, 82.5),     # torque predicted on a trajectory never fitted, synchronised with the video
    "references": (83.5, 94.5),     # payload, static postures, balance motion on the force plate
    "motions": (104.3, 110.7),      # the nine human motions of the chain, human and robot
    "conditions": (111.3, 143.3),   # the four training conditions, played at 4x
}
ENC = ["-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]


def run(cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", type=Path, default=HERE.parents[1] / "robot_identification")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    fig, video = a.repo / "paper" / "figures", a.repo / "videos" / "supplementary_video.mp4"
    IMG.mkdir(parents=True, exist_ok=True)
    VID.mkdir(parents=True, exist_ok=True)

    def todo(p):
        return a.force or not p.exists()

    for f in FIGURES:
        out = IMG / f"{f}.png"
        if todo(out):
            run(["pdftoppm", "-png", "-r", 220, "-singlefile", fig / f"{f}.pdf", out.with_suffix("")])
            print(out.name)
    for f in PHOTOS:
        out = IMG / f
        if todo(out):
            shutil.copy(fig / f, out)
            print(out.name)

    out = VID / "overview.mp4"
    if todo(out):
        run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "scale=1280:-2", *ENC, "-crf", 26,
             "-c:a", "aac", "-b:a", "96k", out])
        run(["ffmpeg", "-v", "error", "-y", "-ss", 1, "-i", video, "-frames:v", 1, "-vf", "scale=1280:-2", "-q:v", 3,
             VID / "overview.jpg"])
        print(out.name)
    for name, (t0, t1) in CLIPS.items():
        out = VID / f"{name}.mp4"
        if todo(out):
            run(["ffmpeg", "-v", "error", "-y", "-ss", t0, "-t", round(t1 - t0, 2), "-i", video, "-an", "-vf", "scale=1280:-2",
                 *ENC, "-crf", 27, out])
            run(["ffmpeg", "-v", "error", "-y", "-ss", t0 + 1, "-i", video, "-frames:v", 1, "-vf", "scale=1280:-2",
                 "-q:v", 3, VID / f"{name}.jpg"])
            print(out.name)


if __name__ == "__main__":
    main()
