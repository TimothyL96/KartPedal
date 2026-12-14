"""Bounded previews of verified logger data and reviewed exchange output."""
import csv
import json
import tempfile
from pathlib import Path

import numpy as np

from engine import AXES
from markers import logged_edges
from pipeline import verify_raw


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def inspect_recordings(job, root, scratch, notify, cancel):
    """Stay off Tk's thread. Never chart unverified raw files."""
    review = {}
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        for side, leg in job["legs"].items():
            if cancel.is_set():
                break
            notify(f"Checking {side} journal, sequence and sensor records…")
            verified = Path(folder) / side
            qc = verify_raw(root / leg["directory"], verified, cancel)
            if qc["issues"]:
                raise ValueError(f"{side} integrity failed. " + " ".join(qc["issues"]) +
                                 " Preserve the original and inspect the card in LVZ tools.")
            config = read_json(verified / "meta.json")["config"]
            signals = {}
            for sensor in ("shoe", "shin"):
                traces = []
                for path in sorted(verified.glob(f"imu_{sensor}_e*.bin")):
                    # Preview of the first minute, split at sequence losses and epochs.
                    with path.open("rb") as f:
                        f.seek(48)
                        rows = np.fromfile(f, AXES, 6000)
                    if not rows.size:
                        continue
                    t = rows["us"] * 1e-6
                    g = np.linalg.norm(rows["axes"][:, 3:], axis=1) * config[sensor]["gyro_range_dps"] / 32768
                    breaks = np.flatnonzero((np.diff(rows["seq"]) != 1) | (np.diff(t) > .03)) + 1
                    traces.extend(np.split(np.column_stack((t, g)), breaks))
                    break
                signals[sensor] = traces
            review[side] = dict(streams=qc["streams"], signals=signals, markers=logged_edges(verified))
    return review


def stream_summary(streams):
    count, lost, clipped = (sum(row[k] for row in streams) for k in ("count", "known_lost", "clipped"))
    return f"{count:,} verified records     {lost:,} known losses     {clipped:,} clipped"


def motion_summary(path):
    """Retain broken lines through invalid intervals, even in long recordings."""
    rows = np.memmap(path, dtype="<f4", mode="r").reshape(-1, 3)
    good = (rows[:, 2] == 0) & np.isfinite(rows[:, :2]).all(axis=1)
    starts = np.flatnonzero(good & ~np.r_[False, good[:-1]])
    ends = np.flatnonzero(good & ~np.r_[good[1:], False]) + 1
    traces = []
    stride = max(1, len(rows) // 4000)
    if len(starts) <= 2000:
        for a, b in zip(starts, ends):
            indices = np.arange(a, b, stride)
            traces.append(np.column_stack((indices / 100, rows[indices, :2])))
    gaps = len(starts) - 1 + int(not good[0]) + int(not good[-1])
    return traces, gaps, len(rows) / 100


def review_output(run):
    root = run / "exchange"
    manifest = read_json(root / "manifest.json")
    review = {}
    for side in manifest["legs"]:
        leg = root / side
        clock = read_json(leg / "clocks.json")
        quality = read_json(leg / "quality.json")
        calibration = read_json(leg / "calibration.json")
        traces, gaps, duration = motion_summary(run / (side + "-motion.f32"))
        with (leg / "events.csv").open(encoding="utf8", newline="") as f:
            events = aligned = 0
            for row in csv.DictReader(f):
                if row["candidate"] and row["valid"] == "1":
                    events += 1
                    aligned += bool(row["uncertainty_s"])
        review[side] = dict(clock=clock, counts=quality["counts"], calibration=calibration,
                            streams=quality["integrity"]["streams"], traces=traces, gaps=gaps,
                            duration=duration, events=events, aligned=aligned)
    with (root / "intervals.csv").open(encoding="utf8", newline="") as f:
        joint = sum(1 for _ in csv.DictReader(f))
    return manifest, review, joint


def draw(canvas, lines, palette, windows=(), end=None):
    """Draw time series as separate runs. No extrapolation or gap filling."""
    canvas.delete("all")
    width, height = canvas.winfo_width(), canvas.winfo_height()
    if width < 140 or height < 50:
        return
    runs = [(a, col, color) for arrays, col, color in lines for a in arrays if len(a)]
    label = dict(fill=palette["sub"], font=("Consolas", 10))
    if not runs:
        canvas.create_text(10, 20, anchor="w", text="No continuous preview available", **label)
        return
    left = min(a[0, 0] for a, _, _ in runs) if end is None else 0
    right = end or max(a[-1, 0] for a, _, _ in runs)
    low = min(0, min(np.min(a[:, col]) for a, col, _ in runs))
    high = max(1, max(np.max(a[:, col]) for a, col, _ in runs))

    def x(t):
        return 68 + (t - left) / max(.001, right - left) * (width - 84)

    def y(v):
        return 12 + (high - v) / (high - low) * (height - 44)

    for i, (a, b) in enumerate(zip(windows[::2], windows[1::2])):
        if left <= a < b <= right:
            canvas.create_rectangle(x(a), 8, x(b), height - 29, fill=palette["bands"][i], outline="")
    levels = [low, high]
    if min(y(low) - y(0), y(0) - y(high)) > 22:
        levels.append(0)
    for level in levels:
        canvas.create_line(68, y(level), width - 16, y(level), fill=palette["rule"])
        canvas.create_text(60, y(level), text=f"{level:.1f}", anchor="e", **label)
    for t, anchor in [(left, "w"), ((left + right) / 2, "center"), (right, "e")]:
        canvas.create_text(x(t), height - 14, text=f"{t:.2f} s", anchor=anchor, **label)
    for a, col, color in runs:
        points = np.column_stack((x(a[:, 0]), y(a[:, col]))).ravel().tolist()
        if len(points) >= 4:
            canvas.create_line(*points, fill=color, width=1.6)
        else:
            canvas.create_oval(*points, points[0] + 2, points[1] + 2, fill=color, outline="")
