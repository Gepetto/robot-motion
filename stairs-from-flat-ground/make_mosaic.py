#!/usr/bin/env python3
"""Mosaic clips of the stairs-from-flat-ground page: the sorted GoPro clips of the R1, cropped on the right; faces blurred in the clips of BLUR.

    python3 stairs-from-flat-ground/make_mosaic.py --src ~/Videos/R1_stairs_v69/sorted --model face_detection_yunet_2023mar.onnx
    python3 stairs-from-flat-ground/make_mosaic.py ... --force        # rebuilds everything
    python3 stairs-from-flat-ground/make_mosaic.py ... --preview DIR  # also writes contact sheets of the blurred clips

Faces: YuNet (opencv_zoo, models/face_detection_yunet), run on every frame at full resolution and on a 2x upscale of
the frame, so that the small faces of the operators in the back are found. Each detection is enlarged and held for
HOLD frames before and after, then blurred. Extra boxes can be forced per clip in MANUAL. Check the previews.
Crop: CROP (w, h, x, y) of the 1920x1080 frame, which removes the right of the room.
Outputs, per clip: static/videos/mosaic/<name>.mp4 (640x360, for the tiles), <name>_hd.mp4 (1280x720, opened on click)
and <name>.jpg (poster). Needs ffmpeg and python with opencv (opencv-python-headless) and numpy.
"""
import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "static" / "videos" / "mosaic"
CROP = (1600, 900, 0, 90)
HOLD = 12           # frames a detection is kept before and after
GROW = 2.2          # size of the blurred ellipse, relative to the detected face box
SCORE = 0.55
# clip name: list of (t0, t1, x, y, w, h) in seconds and pixels of the source frame, always blurred
MANUAL = {}
EXCLUDE = {"gx012000_olivier_looking"}  # clips not put on the page
# only these clips are blurred (people in the frame: the pushes, a person walking in front of the camera);
# in the others the detector mostly blurs the robot
# (push_backward_up is not blurred: the head of the operator stays out of the frame)
BLUR = {"gx012003_push_front_down", "gx012002_hard_push", "gx012002_small_push",
        "gx012004_down_small"}


def detector(model, w, h):
    d = cv2.FaceDetectorYN.create(str(model), "", (w, h), SCORE, 0.3, 5000)
    return d


def detect(det, det2, frame):
    boxes = []
    _, f = det.detect(frame)
    if f is not None:
        boxes += [tuple(r[:4]) for r in f]
    big = cv2.resize(frame, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
    _, f = det2.detect(big)
    if f is not None:
        boxes += [tuple(r[:4] / 2) for r in f]
    return boxes


def blur(frame, boxes):
    if not boxes:
        return frame
    k = max(31, (min(frame.shape[:2]) // 12) | 1)
    soft = cv2.GaussianBlur(frame, (k, k), 0)
    mask = np.zeros(frame.shape[:2], np.uint8)
    for x, y, w, h in boxes:
        cx, cy = x + w / 2, y + h / 2
        ax, ay = int(w * GROW / 2) + 4, int(h * GROW / 2) + 4
        cv2.ellipse(mask, (int(cx), int(cy)), (ax, ay), 0, 0, 360, 255, -1)
    mask = cv2.GaussianBlur(mask, (21, 21), 0)[..., None] / 255.0
    return (frame * (1 - mask) + soft * mask).astype(np.uint8)


def process(src, model, name, preview):
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    h, w = frames[0].shape[:2]
    det, det2 = detector(model, w, h), detector(model, 2 * w, 2 * h)
    found = [detect(det, det2, f) for f in frames] if name in BLUR else [[] for _ in frames]
    n_det = sum(len(b) for b in found)
    held = [[] for _ in frames]
    for i, b in enumerate(found):
        for j in range(max(0, i - HOLD), min(len(frames), i + HOLD + 1)):
            held[j] += b
    for t0, t1, x, y, bw, bh in MANUAL.get(name, []):
        for i in range(int(t0 * fps), min(len(frames), int(t1 * fps) + 1)):
            held[i].append((x, y, bw, bh))

    cw, ch, cx, cy = CROP
    enc = ["-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{cw}x{ch}", "-r", f"{fps}",
           "-i", "-",
           "-vf", "scale=640:360", *enc, "-crf", "30", str(OUT / f"{name}.mp4"),
           "-vf", "scale=1280:720", *enc, "-crf", "26", str(OUT / f"{name}_hd.mp4")]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    shots = []
    for i, (f, b) in enumerate(zip(frames, held)):
        g = blur(f, b)[cy:cy + ch, cx:cx + cw]
        p.stdin.write(np.ascontiguousarray(g).tobytes())
        if i == len(frames) // 3:
            cv2.imwrite(str(OUT / f"{name}.jpg"), cv2.resize(g, (640, 360), interpolation=cv2.INTER_AREA),
                        [cv2.IMWRITE_JPEG_QUALITY, 80])
        if preview and i % int(fps // 2) == 0:
            shots.append(cv2.resize(g, (480, 270)))
    p.stdin.close()
    p.wait()
    if preview:
        rows = [np.hstack(shots[k:k + 6] + [np.zeros_like(shots[0])] * (6 - len(shots[k:k + 6])))
                for k in range(0, len(shots), 6)]
        cv2.imwrite(str(Path(preview) / f"{name}.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 75])
    return n_det


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=Path.home() / "Videos" / "R1_stairs_v69" / "sorted")
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--preview", type=Path)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.preview:
        a.preview.mkdir(parents=True, exist_ok=True)
    for src in sorted(a.src.glob("*.MP4")):
        name = src.stem.lower()
        if name in EXCLUDE:
            continue
        if a.force or not (OUT / f"{name}.mp4").exists():
            n = process(src, a.model, name, a.preview)
            print(f"{name}: {n} face detections")


if __name__ == "__main__":
    main()
