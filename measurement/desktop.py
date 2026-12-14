"""Offline outing preparation, measurement review and exchange publication."""
import gc
import os
import queue
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from copy import deepcopy
from datetime import datetime
from tkinter import filedialog, ttk
from pathlib import Path

import outing
import package_check
from desktop_controls import DARK, LIGHT, LegForm, apply_theme, button, divider, field, item, label, row
from desktop_review import draw, inspect_recordings, read_json, review_output, stream_summary
from pipeline import HERE


STATE = HERE / "user-data"
NAMES = {"L": "Left", "R": "Right"}


def stamp():
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")


class Desk:
    def __init__(self, root, state=STATE):
        self.root, self.state = root, Path(state)
        self.data = self.state / "exports"
        self.palette = LIGHT
        self.messages = queue.Queue()
        self.busy = False
        self.stage = self.relink = None
        self.discovered = None
        self.job = None
        self.out = None
        self.screen = self.home
        self.status = tk.StringVar()
        self.context = tk.StringVar(value="Offline")
        root.title("KartPedal")
        root.minsize(720, 480)
        root.geometry(f"{min(1030, root.winfo_screenwidth()-50)}x{min(780, root.winfo_screenheight()-90)}")
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.report_callback_exception = lambda kind, value, tb: self.error(value)
        apply_theme(root, self.palette)
        head = ttk.Frame(root, padding=(22, 10))
        head.pack(fill="x")
        item(head, "KartPedal", "Section.TLabel")
        self.theme = button(head, "Dark", self.switch, side="right")
        self.lvz = button(head, "LVZ tools", self.legacy, side="right")
        ttk.Label(head, textvariable=self.context, style="Sub.TLabel").pack(side="left", padx=12)
        ttk.Separator(root).pack(fill="x")
        self.foot = ttk.Frame(root, padding=(22, 12))
        self.foot.pack(side="bottom", fill="x")
        ttk.Separator(root).pack(side="bottom", fill="x")
        self.notice = ttk.Label(root, textvariable=self.status, style="Alert.TLabel", padding=(22, 4), wraplength=640)
        self.notice.pack(side="bottom", fill="x")
        self.notice.bind("<Configure>", lambda e: self.notice.configure(wraplength=max(300, e.width - 52)))
        self.scroll = tk.Canvas(root, highlightthickness=0, background=self.palette["bg"])
        self.bar = ttk.Scrollbar(root, orient="vertical", command=self.scroll.yview)
        self.scroll.configure(yscrollcommand=self.bar.set)
        self.bar.pack(side="right", fill="y")
        self.scroll.pack(fill="both", expand=True)
        self.body = ttk.Frame(self.scroll, padding=(24, 14))
        self.window = self.scroll.create_window(0, 0, window=self.body, anchor="nw")
        self.scroll.bind("<Configure>", lambda e: self.scroll.itemconfigure(self.window, width=e.width))
        self.body.bind("<Configure>", lambda e: self.scroll.configure(scrollregion=self.scroll.bbox("all")))
        root.bind("<MouseWheel>", self.wheel)
        root.bind("<FocusIn>", self.scroll_focus)
        root.bind("<Control-o>", lambda _: self.choose() if not self.busy and self.screen == self.home else None)
        root.bind("<Escape>", lambda _: self.stop() if self.busy else None)
        self.home()
        self.timer = root.after(60, self.poll)

    def wheel(self, event):
        if self.scroll.yview() != (0., 1.):
            self.scroll.yview_scroll(-int(event.delta / 120), "units")

    def scroll_focus(self, event):
        if str(event.widget).startswith(str(self.body)):
            y = event.widget.winfo_rooty() - self.scroll.winfo_rooty()
            if y < 0 or y + event.widget.winfo_height() > self.scroll.winfo_height():
                top = event.widget.winfo_rooty() - self.body.winfo_rooty()
                self.scroll.yview_moveto(max(0, top - 65) / max(1, self.body.winfo_height()))

    def switch(self):
        self.palette = DARK if self.palette == LIGHT else LIGHT
        apply_theme(self.root, self.palette)
        self.theme.configure(text="Dark" if self.palette == LIGHT else "Light")
        self.scroll.configure(background=self.palette["bg"])
        position, message = self.scroll.yview()[0], self.status.get()
        self.screen()
        self.status.set(message)
        self.root.update_idletasks()
        self.scroll.yview_moveto(position)

    def legacy(self):
        subprocess.Popen([sys.executable, "-B", str(HERE / "app.py"), "--lvz"])

    def page(self, screen, title, step=""):
        self.screen = screen
        self.status.set("")
        for parent in (self.body, self.foot):
            for obj in parent.winfo_children():
                obj.destroy()
        self.scroll.yview_moveto(0)
        if step:
            label(self.body, step, "Trace.TLabel")
        label(self.body, title, "Head.TLabel")
        return self.body

    def forward(self, title, callback):
        self.next = button(self.foot, title, callback, True, "right")

    def error(self, value):
        self.status.set(str(value)[:400] or "Processing stopped. Check the selected recording and retry.")

    def work(self, message, task, done):
        if self.busy:
            return
        self.busy = True
        self.theme.state(["disabled"])
        self.lvz.state(["disabled"])
        self.cancel = threading.Event()
        self.done = done
        self.restore = self.screen
        self.relink = None
        p = self.page(self.screen, message)
        self.progress = ttk.Progressbar(p, mode="indeterminate")
        self.progress.pack(fill="x", pady=18)
        self.progress.start(15)
        self.activity = label(p, "Checking the selected files…", "Sub.TLabel")
        self.cancel_button = button(self.foot, "Cancel", self.stop, side="right")

        def worker():
            try:
                result = task(lambda t: self.messages.put(("note", t)), self.cancel)
                self.messages.put(("complete", result))
            except Exception as exc:
                self.messages.put(("error", str(exc)))

        # Destroy Tk variable cycles from the previous view on the GUI thread.
        gc.collect()
        threading.Thread(target=worker, daemon=True).start()

    def stop(self):
        self.cancel.set()
        self.cancel_button.state(["disabled"])
        self.status.set("Stopping after the current operation. Keep this window open.")

    def poll(self):
        try:
            while not self.messages.empty():
                kind, value = self.messages.get()
                if kind == "note":
                    if not value.startswith("Export ready"):
                        self.activity.configure(text=value)
                    continue
                self.busy = False
                self.progress.stop()
                self.theme.state(["!disabled"])
                self.lvz.state(["!disabled"])
                if kind == "error" or self.cancel.is_set():
                    self.restore()
                    if self.relink and not self.cancel.is_set():
                        button(self.foot, "Relink folder...", self.relink, side="right")
                    if self.restore == self.sync:
                        self.discard()
                    self.error("Cancelled. No package published." if self.cancel.is_set() else value)
                else:
                    try:
                        self.done(value)
                    except Exception as exc:
                        self.restore()
                        self.error(exc)
        finally:
            self.timer = self.root.after(60, self.poll)

    def discard(self):
        if self.stage:
            self.stage.cleanup()
            self.stage = None

    def close(self):
        if self.busy:
            self.stop()
            return
        self.discard()
        self.root.after_cancel(self.timer)
        self.root.destroy()
        self.root.report_callback_exception = None
        self.screen = self.restore = self.done = self.relink = None


    def home(self):
        self.discard()
        self.job = self.discovered = self.out = None
        self.context.set("Offline")
        p = self.page(self.home, "Prepare an outing for Karting 7")
        label(p, "Start with a copy of one or both logger folders. Keep original boot names, clips and GPS files together.", "Sub.TLabel")
        actions = row(p, 14)
        self.open = button(actions, "Open outing…", self.choose, True)
        self.open.focus_set()
        button(actions, "Open saved…", self.reopen)
        self.demo = button(actions, "Try synthetic demo", self.example)
        divider(p)
        label(p, "From the recording to the track", "Section.TLabel")
        for i, text in enumerate(("Confirm the side and boot for this stint.",
                                  "Review calibration and match any filmed pulses.",
                                  "Inspect gaps, timing and ankle motion before export."), 1):
            line = row(p, 6)
            item(line, f"0{i}", "Data.TLabel")
            item(line, text)
        latest = sorted((self.state / "outings").glob("*.json"), reverse=True)
        if latest:
            divider(p)
            label(p, "Recent work", "Section.TLabel")
            for path in latest[:3]:
                button(row(p), path.stem, lambda file=path: self.resume(file))
        divider(p)
        label(p, "No camera or GPS required. Use LVZ tools for older settings.", "Sub.TLabel")

    def choose(self):
        folder = filedialog.askdirectory(title="Open a private outing or boot folder")
        if folder:
            self.scan(Path(folder))

    def scan(self, root):
        def ready(found):
            self.discard()
            self.job = self.out = None
            self.base, self.discovered = root, found
            self.context.set("Recording review")
            self.session = tk.StringVar(value=root.name)
            self.selection = {}
            for side in NAMES:
                options = [b["path"] for b in found["boots"] if b["side"] == side and not b["issues"]]
                self.selection[side] = tk.StringVar(value=options[0] if len(options) == 1 else "")
            self.recordings()

        self.work("Finding recordings", lambda notify, cancel: outing.discover(root, cancel=cancel), ready)

    def recordings(self):
        found = self.discovered
        p = self.page(self.recordings, "Review recordings", "1 of 4    Recordings")
        label(p, str(self.base), "Sub.TLabel")
        valid = False
        for side, name in NAMES.items():
            line = row(p, 7)
            item(line, name + " leg", "Section.TLabel", 11)
            boots = [b for b in found["boots"] if b["side"] == side]
            choices = [b["path"] for b in boots if not b["issues"]]
            if choices:
                valid = True
                field(line, self.selection[side], options=choices, expand=True)
                button(line, "Omit", lambda v=self.selection[side]: v.set(""))
                if len(choices) > 1:
                    label(p, "Choose one boot for this stint or leave this leg blank.", "Alert.TLabel")
            else:
                item(line, "No usable recording", "Sub.TLabel")
            for b in boots:
                note = "   ".join(b["issues"]) or b["suggestion"]
                label(p, f"{b['path']}    {b['device']}    {len(b['markers'])} marker rises    {note}",
                      "Alert.TLabel" if b["issues"] else "Sub.TLabel")
        if valid:
            line = row(p, 7)
            item(line, "Stint name", width=14)
            field(line, self.session, expand=True)
            label(p, "Confirm that the selected boots belong to one stint and fit. Use a new job after a reset or refit.")
            if self.job:
                label(p, "Changing the boot selection clears calibration and timing for this job.", "Alert.TLabel")
            self.forward("Confirm recordings", self.confirm)
        else:
            if found["boots"]:
                label(p, "Repair the copy and open the outing again.", "Alert.TLabel")
            self.forward("Open outing…", self.choose)
        for issue in dict.fromkeys(found["issues"]):
            label(p, issue, "Alert.TLabel")
        divider(p)
        for key, name in (("videos", "Camera chapters"), ("gps", "GPS files")):
            label(p, f"{name}    {len(found[key])}", "Section.TLabel")
            label(p, "\n".join(found[key]) or "Optional", "Sub.TLabel")
        button(self.foot, "Start over", self.home)

    def confirm(self):
        selections = {s: v.get() for s, v in self.selection.items() if v.get()}
        if not selections:
            raise ValueError("Select one or both boots before confirming.")
        session = self.session.get().strip()
        if self.job and selections == {side: leg["directory"] for side, leg in self.job["legs"].items()}:
            self.job["session_id"] = session or self.base.name
            self.calibrate()
            return
        videos = self.discovered["videos"]
        self.prepare(lambda cancel: (outing.prepare(self.base, selections, session, cancel), self.base, videos))

    def example(self):
        def load(cancel):
            source = read_json(HERE / "example-exchange.json")
            selected = {s: v["directory"] for s, v in source["legs"].items()}
            job = outing.prepare(HERE, selected, source["session_id"], cancel)
            for side, leg in source["legs"].items():
                job["legs"][side].update(leg)
            job["reference"] = source["reference"]
            return job, HERE, ["artifacts/outing/synthetic-camera.mp4"]
        self.prepare(load)

    def reopen(self):
        path = filedialog.askopenfilename(title="Resume an outing", initialdir=self.state / "outings",
                                          filetypes=[("Outing", "*.json")])
        if path:
            self.resume(Path(path))

    def resume(self, path, root=None):
        def load(cancel):
            job, base = outing.load_job(path, root, cancel=cancel)
            # An older job may share only a drive root. Never crawl it implicitly.
            videos = [job["video"]] if job.get("video") else []
            for leg in job["legs"].values():
                videos.extend(c["file"] for c in leg.get("chapters", []))
            if base == HERE:
                videos.append("artifacts/outing/synthetic-camera.mp4")
            elif base.parent != base and read_json(path).get("outing_version") == 1:
                videos.extend(outing.discover(base, cancel=cancel)["videos"])
            videos = list(dict.fromkeys(videos))
            return job, base, videos
        self.prepare(load, path)

    def prepare(self, load, path=None):
        def task(notify, cancel):
            job, root, videos = load(cancel)
            self.state.mkdir(parents=True, exist_ok=True)
            recordings = inspect_recordings(job, root, self.state, notify, cancel)
            return job, root, videos, recordings

        def ready(result):
            self.discard()
            self.job, self.base, self.videos, self.recorded = result
            self.job["synthetic"] = self.job.get("synthetic", False) or any(
                read_json(self.base / leg["directory"] / "meta.json")["device_id"].startswith("synthetic-")
                for leg in self.job["legs"].values())
            if path:
                self.discovered = None
                for side, leg in self.job["legs"].items():
                    if leg.get("auto_led") and not leg.get("chapters") and self.job.get("video"):
                        ids = leg.get("marker_ids") or [k for k, _ in self.recorded[side]["markers"]]
                        leg["chapters"] = [dict(file=self.job["video"], offset_s=0,
                                                led_roi=leg.get("led_roi", []), marker_ids=ids)]
            self.out = None
            self.context.set(("Synthetic demo" if self.base == HERE else "Synthetic") if self.job.get("synthetic") else "Recording session")
            self.reference = tk.StringVar(value=self.job.get("reference") or "")
            self.kind = tk.StringVar(value=self.job.get("reference_kind") or "Unspecified")
            self.forms = {s: LegForm(v, self.recorded[s]["markers"]) for s, v in self.job["legs"].items()}
            self.calibrate()

        self.work("Checking recordings", task, ready)
        if path:
            def retry():
                folder = filedialog.askdirectory(title="Locate the moved outing folder")
                if folder:
                    self.resume(path, Path(folder))
            self.relink = retry
        else:
            self.relink = None

    def calibrate(self):
        p = self.page(self.calibrate, "Calibrate each mounting", "2 of 4    Calibration")
        label(p, "Use the filmed hold, common rocking and positive segment. Times are seconds on the selected clock.", "Sub.TLabel")
        for side, form in self.forms.items():
            data = self.recorded[side]
            line = row(p, 8)
            item(line, NAMES[side] + " leg", "Section.TLabel")
            label(p, stream_summary(data["streams"]), "Data.TLabel")
            label(p, self.job["legs"][side]["directory"], "Sub.TLabel")
            form.calibration(p, data["signals"], self.palette)
            divider(p)
        button(self.foot, "Recordings" if self.discovered else "Start over", self.recordings if self.discovered else self.home)
        self.forward("Synchronize", self.check_windows)

    def check_windows(self):
        for side, form in self.forms.items():
            try:
                form.boundaries()
            except ValueError as exc:
                self.error(f"{NAMES[side]} leg. {exc}")
                return
        self.sync()

    def sync(self):
        p = self.page(self.sync, "Match independent clocks", "3 of 4    Synchronization")
        label(p, "For local motion, use logger seconds and leave both legs local. To align, name the exact reference used for every observation.", "Sub.TLabel")
        line = row(p, 10)
        item(line, "Reference ID")
        field(line, self.reference, expand=True)
        item(line, "Clock")
        field(line, self.kind, 14, ["Unspecified", "camera", "racebox"])
        for side, form in self.forms.items():
            divider(p)
            label(p, NAMES[side] + " leg", "Section.TLabel")
            form.sync(p, self.videos, self.base, self.redraw_sync)
        button(self.foot, "Calibration", self.calibrate)
        button(self.foot, "Save work", self.save)
        self.forward("Check quality", self.preview)

    def redraw_sync(self):
        top = self.scroll.canvasy(0)
        self.sync()
        self.root.update_idletasks()
        self.scroll.yview_moveto(top / max(1, self.body.winfo_height()))

    def value(self):
        job = deepcopy(self.job)
        for key in ("reference", "reference_kind"):
            job.pop(key, None)
        for side, form in self.forms.items():
            try:
                form.write(job["legs"][side])
            except ValueError as exc:
                raise ValueError(f"{NAMES[side]} leg. {exc}") from exc
        if any(f.mode.get() != "Local only" for f in self.forms.values()):
            if not self.reference.get().strip():
                raise ValueError("Enter the name of the shared reference or select Local only.")
            if self.kind.get() == "Unspecified" and not job.get("synthetic"):
                raise ValueError("Select camera or racebox to identify the reference clock.")
            job["reference"] = self.reference.get().strip()
            if self.kind.get() != "Unspecified":
                job["reference_kind"] = self.kind.get()
            if any(f.clock.get() == "Video seconds" or f.mode.get() == "Camera frames"
                   for f in self.forms.values()) and self.kind.get() != "camera":
                raise ValueError("Choose the camera clock for frame observations or video calibration.")
        return job

    def save(self):
        job = self.value()
        path = self.state / "outings" / (stamp() + ".json")

        def persist(notify, cancel):
            outing.save_job(job, self.base, path, cancel=cancel)
            return path

        def ready(saved):
            self.sync()
            self.status.set(f"Saved {saved.name} under Recent work.")
        self.work("Saving source fingerprints", persist, ready)


    def preview(self):
        job = self.value()
        self.discard()
        self.data.mkdir(parents=True, exist_ok=True)
        self.stage = tempfile.TemporaryDirectory(prefix=".review-", dir=self.data)
        self.run = Path(self.stage.name) / "run"
        self.destination = self.data / stamp()

        def process(notify, cancel):
            report = outing.export(job, self.base, self.run, notify, cancel)
            notify("Reading coverage, marker fits and event candidates…")
            return report, review_output(self.run)

        def ready(result):
            self.report, (self.manifest, self.review, self.joint) = result
            self.reviewed_job = read_json(self.run / "settings.json")
            self.quality()

        self.work("Checking measurement quality", process, ready)

    def back(self):
        self.discard()
        self.sync()

    def quality(self):
        m = self.manifest
        p = self.page(self.quality, "Exchange ready" if self.out else "Check quality before export",
                      "4 of 4    Exchange v1")
        ref = m.get("reference") or "Local clocks"
        source = "Synthetic" if m["synthetic"] else "Recorder data"
        label(p, f"{source}     {m['session_id']}     {ref}     {m.get('reference_kind') or ''}", "Data.TLabel")
        for side, data in self.review.items():
            c = data["counts"]
            fit = data["clock"]["alignment"]
            valid, total = c["valid"], m["legs"][side]["rows"]
            line = row(p, 3)
            item(line, NAMES[side], "Section.TLabel", 7)
            item(line, f"{valid / total:.2%} valid    {data['gaps']} gaps", "Data.TLabel")
            if fit:
                item(line, f"Aligned    ±{fit['uncertainty_s']*1000:.1f} ms estimated", "Trace.TLabel")
            else:
                item(line, "Local only", "Alert.TLabel")
            if not fit and self.forms[side].mode.get() != "Local only":
                label(p, self.report["legs"][side].get("sync_issue") or "Review marker evidence.", "Alert.TLabel")
        label(p, f"{self.joint} joint candidates. Includes sensor counts, calibration, clocks, gaps, ankle estimates at 100 Hz and events. Original media stays separate.", "Sub.TLabel")
        label(p, str((self.out or self.destination) / "exchange"), "Data.TLabel")
        for warning in self.report.get("warnings", []):
            label(p, warning, "Alert.TLabel")
        for side, data in self.review.items():
            divider(p)
            label(p, NAMES[side] + " leg", "Section.TLabel")
            self.details(p, data)
        if self.out:
            button(self.foot, "New outing", self.home)
            self.forward("Open exchange folder", lambda: os.startfile(self.out / "exchange"))
        else:
            button(self.foot, "Edit timing", self.back)
            self.forward("Export for Karting 7", self.publish)

    def details(self, p, data):
        c = data["counts"]
        clock, fit = data["clock"], data["clock"]["alignment"]
        label(p, stream_summary(data["streams"]), "Data.TLabel")
        label(p, f"{c['valid']:,} valid    {c['missing_or_uncertain']:,} missing or uncertain    "
                 f"{c['reacquiring']:,} reacquiring    {c['off_axis']:,} off-axis", "Data.TLabel")
        if data["events"]:
            role = data["calibration"].get("assignment")
            label(p, f"{data['events']} {role} candidates, {data['aligned']} within clock support. Verify with footage.")
        else:
            label(p, "Motion only. No supported action candidates.")
        if data["gaps"] or any(s["clipped"] for s in data["streams"]):
            label(p, "Review missing or clipped data before comparison. Blank intervals have no usable estimate.", "Alert.TLabel")
        if fit:
            label(p, f"Logger support {fit['low']:.3f}–{fit['high']:.3f} s    "
                     f"offset {fit['offset_s']:+.5f} s    drift {fit['drift_ppm']:+.1f} ppm", "Data.TLabel")
            label(p, f"Independent checks {fit['withheld']}    max residual {fit['residual_ms']:.5f} ms    "
                     f"resolution {fit['resolution_s']*1000:.2f} ms", "Data.TLabel")
        if clock["markers"]:
            label(p, "Marker ID     Use     Source     Reference time     Residual", "Sub.TLabel")
        for key, marker in clock["markers"].items():
            frame = f"ch {marker['chapter']+1} frame {marker['frame']}" if "chapter" in marker else "manual"
            residual = f"{fit['residuals_s'][key]*1000:+.5f} ms" if fit else "unverified"
            label(p, f"{key}    {marker['role']}    {frame}    {marker['pts']:.5f} s    {residual}", "Data.TLabel")
        label(p, "Local elapsed seconds from the first committed sample. Traces are sampled for display.", "Sub.TLabel")
        for i, (name, color) in enumerate((("Ankle angle (°)", "accent"), ("Angular rate (°/s)", "other")), 1):
            label(p, name, "Trace.TLabel" if i == 1 else "Alert.TLabel")
            plot = tk.Canvas(p, height=115, highlightthickness=0, background=self.palette["field"])
            plot.pack(fill="x")
            plot.bind("<Configure>", lambda e, col=i, key=color: draw(
                e.widget, [(data["traces"], col, self.palette[key])], self.palette, end=data["duration"]))

    def publish(self):
        def check(notify, cancel):
            notify("Rechecking the original files and exchange checksums…")
            outing.validate_job(self.reviewed_job, self.base, cancel=cancel)
            package_check.validate(self.run / "exchange")
            if read_json(self.run / "exchange" / "manifest.json") != self.manifest:
                raise ValueError("The reviewed package changed. Edit timing and check quality again.")

        def commit(_):
            if self.destination.exists():
                raise ValueError("This output already exists. Return to timing and check quality again.")
            self.run.rename(self.destination)
            self.out = self.destination
            self.discard()
            self.quality()
        self.work("Verifying before export", check, commit)
