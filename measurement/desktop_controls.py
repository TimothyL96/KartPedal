"""Native controls and per-leg form state for the outing desk."""
import math
import tkinter as tk
from tkinter import ttk

from desktop_review import draw

LIGHT = dict(bg="#f4f6f8", field="#ffffff", ink="#132937", sub="#475d6b", rule="#bfced7",
             accent="#006354", other="#a4480b", active="#084e44", on="#ffffff",
             bands=("#dcefeb", "#e1e8f6", "#ffddbd"))
DARK = dict(bg="#121c23", field="#1d2b35", ink="#f1f6f7", sub="#b9cbd6", rule="#516875",
            accent="#68ddbc", other="#ffb06e", active="#9bf1d8", on="#102822",
            bands=("#123d39", "#263e59", "#573817"))
MONO = ("Consolas", 10)
FONT = ("Segoe UI", 10)


def apply_theme(root, p):
    style = ttk.Style(root)
    if style.theme_use() != "clam":
        style.theme_use("clam")
    root.configure(background=p["bg"])
    style.configure(".", background=p["bg"], foreground=p["ink"], font=FONT,
                    bordercolor=p["rule"], focuscolor=p["other"], lightcolor=p["rule"], darkcolor=p["rule"])
    style.configure("Head.TLabel", font=("Segoe UI Semibold", 16))
    style.configure("Section.TLabel", font=("Segoe UI Semibold", 12))
    style.configure("Sub.TLabel", foreground=p["sub"])
    style.configure("Data.TLabel", font=MONO)
    style.configure("Alert.TLabel", foreground=p["other"])
    style.configure("Trace.TLabel", foreground=p["accent"])
    style.configure("TButton", padding=(11, 6), background=p["field"], borderwidth=1)
    style.map("TButton", background=[("active", p["bands"][0])], foreground=[("disabled", p["sub"])])
    style.configure("Go.TButton", foreground=p["on"], background=p["accent"], focuscolor=p["on"],
                    font=("Segoe UI Semibold", 10), bordercolor=p["accent"], lightcolor=p["accent"],
                    darkcolor=p["accent"])
    style.map("Go.TButton", background=[("active", p["active"])])
    for name in ("TEntry", "TCombobox"):
        style.configure(name, fieldbackground=p["field"], padding=5, arrowcolor=p["ink"])
        style.map(name, fieldbackground=[("readonly", p["field"])], foreground=[("readonly", p["ink"])],
                  bordercolor=[("focus", p["accent"])], background=[("active", p["bands"][0])])
    style.map("TCheckbutton", background=[("active", p["bands"][0])])
    style.configure("TCheckbutton", indicatorbackground=p["field"], indicatorforeground=p["ink"])
    style.configure("Horizontal.TProgressbar", background=p["accent"], troughcolor=p["field"])
    root.option_add("*TCombobox*Listbox.background", p["field"])
    root.option_add("*TCombobox*Listbox.foreground", p["ink"])
    root.option_add("*TCombobox*Listbox.font", FONT)


def row(parent, pady=4):
    frame = ttk.Frame(parent)
    frame.pack(fill="x", pady=pady)
    return frame


def label(parent, text, style="TLabel", pady=3):
    obj = ttk.Label(parent, text=text, style=style, justify="left", wraplength=620)
    obj.pack(fill="x", pady=pady)
    obj.bind("<Configure>", lambda e: obj.configure(wraplength=max(180, e.width - 6)))
    return obj


def item(parent, text, style="TLabel", width=None):
    obj = ttk.Label(parent, text=text, style=style, width=width)
    obj.pack(side="left", padx=(0, 9))
    return obj


def button(parent, title, callback, primary=False, side="left"):
    obj = ttk.Button(parent, text=title, command=callback, style="Go.TButton" if primary else "TButton")
    obj.pack(side=side, padx=(0, 8))
    obj.bind("<Return>", lambda _: obj.invoke())
    return obj


def field(parent, var, width=12, options=None, expand=False):
    if options is not None:
        obj = ttk.Combobox(parent, textvariable=var, values=options, width=width, state="readonly", font=FONT)
        obj.bind("<MouseWheel>", lambda _: "break")
    else:
        obj = ttk.Entry(parent, textvariable=var, width=width, font=MONO)
    obj.pack(side="left", padx=(0, 9), fill="x" if expand else None, expand=expand)
    return obj


def divider(parent):
    ttk.Separator(parent).pack(fill="x", pady=12)


def number(var, title):
    try:
        value = float(var.get())
        if math.isfinite(value):
            return value
    except ValueError:
        pass
    raise ValueError(f"Enter a finite number for {title}.")


class LegForm:
    """Tk variables survive navigation. Build a new leg snapshot only for save or review."""

    def __init__(self, leg, markers):
        self.clock = tk.StringVar(value=leg.get("window_clock", "Logger seconds"))
        windows = leg.get("windows", [])
        self.windows = [tk.StringVar(value=x) for x in windows + [""] * (6 - len(windows))]
        self.mount = tk.StringVar(value=leg.get("mount_id", ""))
        self.refit = tk.BooleanVar(value=leg.get("refit", False))
        self.profile = leg.get("profile")
        self.role = tk.StringVar(value=leg.get("assignment") or "Motion only")
        geo = leg.get("geometry") or {}
        self.checked = tk.BooleanVar(value=geo.get("mount_checked", False))
        self.positive = tk.BooleanVar(value=geo.get("positive_verified", False))
        self.cycles = tk.StringVar(value=geo.get("cycles", ""))
        self.evidence = tk.StringVar(value=geo.get("evidence", ""))
        self.interval = [tk.StringVar(value=t) for t in leg.get("action_window_s") or ["", ""]]
        self.source = tk.StringVar(value=leg.get("marker_source", ""))
        self.resolution = tk.StringVar(value=leg.get("marker_resolution_s", ""))
        self.chapters = [Chapter(c) for c in leg.get("chapters", [])]
        manual = leg.get("markers") or {}
        self.mode = tk.StringVar(value="Camera frames" if self.chapters else "Observed times" if manual else "Local only")
        self.markers = []
        for i, (key, t) in enumerate(markers):
            default = "fit" if i in (0, len(markers) - 1) else "check"
            obs = manual.get(str(key), {})
            self.markers.append((str(key), t, tk.StringVar(value=obs.get("pts", "")),
                                 tk.StringVar(value=obs.get("role") or default)))
        self.advanced = bool(self.role.get() != "Motion only" or self.mount.get() or self.profile or self.refit.get())

    def calibration(self, p, signals, palette):
        line = row(p)
        item(line, "Clock")
        clock = field(line, self.clock, 16, ["Logger seconds", "Video seconds"])
        item(line, "Gyro magnitude (°/s)", "Sub.TLabel")
        item(line, "Shoe", "Trace.TLabel")
        item(line, "Shin", "Alert.TLabel")
        chart = tk.Canvas(p, height=123, highlightthickness=0, background=palette["field"])
        chart.pack(fill="x", pady=3)
        lines = [(signals["shoe"], 1, palette["accent"]), (signals["shin"], 1, palette["other"])]

        def refresh(*_):
            try:
                windows = [float(t.get()) for t in self.windows] if self.clock.get() == "Logger seconds" else []
            except ValueError:
                windows = []
            draw(chart, lines, palette, windows)

        chart.bind("<Configure>", refresh)
        clock.bind("<<ComboboxSelected>>", refresh)
        label(p, "Preview in logger seconds. Bands show complete logger windows only.", "Sub.TLabel")
        line = row(p)
        for i, name in enumerate(("Neutral hold", "Common rocking", "Positive segment")):
            pair = ttk.Frame(line)
            pair.pack(side="left", fill="x", expand=True)
            label(pair, name)
            inputs = row(pair, 1)
            for j in (0, 1):
                var = self.windows[i*2+j]
                box = field(inputs, var, width=7, expand=True)
                box.bind("<KeyRelease>", refresh)
                box.bind("<FocusOut>", refresh)
                if j == 0:
                    item(inputs, "to", "Sub.TLabel")
        advanced = ttk.Frame(p)

        def toggle():
            self.advanced = not self.advanced
            if self.advanced:
                advanced.pack(fill="x")
            else:
                advanced.pack_forget()
        button(row(p), "Mount and action evidence", toggle)
        if self.advanced:
            advanced.pack(fill="x")
        if self.profile:
            label(advanced, f"Reusing {self.profile}. Enter fresh neutral only. Start a new outing after a refit.", "Alert.TLabel")
        line = row(advanced)
        item(line, "Mount ID")
        field(line, self.mount, expand=True)
        ttk.Checkbutton(line, text="Refitted", variable=self.refit).pack(side="left", padx=7)
        item(line, "Role")
        field(line, self.role, 13, ["Motion only", "brake", "throttle"])
        line = row(advanced)
        ttk.Checkbutton(line, text="Mount checked", variable=self.checked).pack(side="left")
        ttk.Checkbutton(line, text="Positive direction verified", variable=self.positive).pack(side="left", padx=9)
        line = row(advanced)
        item(line, "Cycles")
        field(line, self.cycles, 5)
        line = row(advanced)
        item(line, "Evidence")
        field(line, self.evidence, expand=True)
        line = row(advanced)
        item(line, "Action interval (local elapsed s)")
        field(line, self.interval[0], 8)
        item(line, "to")
        field(line, self.interval[1], 8)
        label(advanced, "Only assign a role after at least three controlled cycles. Use seconds from the first committed sample for this interval.", "Sub.TLabel")

    def sync(self, parent, videos, base, redraw):
        line = row(parent)
        item(line, "Timing")
        mode = field(line, self.mode, 17, ["Local only", "Observed times", "Camera frames"])
        mode.bind("<<ComboboxSelected>>", lambda _: redraw())
        item(line, f"{len(self.markers)} logged rises", "Sub.TLabel")
        if self.mode.get() == "Local only":
            label(parent, "No shared alignment. This leg can be inspected on its own clock.", "Sub.TLabel")
            return
        label(parent, "Use first-lit observations. Fit the outside pulses and reserve an interior pulse as an independent check.", "Sub.TLabel")
        if self.mode.get() == "Observed times":
            line = row(parent)
            item(line, "Source")
            field(line, self.source, expand=True)
            item(line, "Resolution (s)")
            field(line, self.resolution)
            header = row(parent)
            for text in ("Marker ID", "Logger s", "Reference s", "Use"):
                item(header, text, "Sub.TLabel", 12)
            for key, t, pts, role in self.markers:
                line = row(parent)
                item(line, key, "Data.TLabel", 13)
                item(line, f"{t:.5f}", "Data.TLabel", 13)
                field(line, pts, 10)
                field(line, role, 8, ["fit", "check"])
        else:
            label(parent, "Use consecutive original chapters only. Enter the verified frame-zero offset in camera reference seconds. Keep stops and edits separate.", "Sub.TLabel")
            if not self.chapters:
                self.chapters.append(Chapter(dict(file=videos[0] if len(videos) == 1 else "", offset_s=0)))
            for i, chapter in enumerate(self.chapters):
                def remove(c=chapter):
                    self.chapters.remove(c)
                    redraw()
                chapter.show(parent, base, videos, self.markers, i, redraw, remove)

            def add():
                self.chapters.append(Chapter({}))
                redraw()
            button(row(parent), "Add chapter", add)

    def boundaries(self):
        fields = self.windows[:2] if self.profile else self.windows
        labels = ("neutral start", "neutral end", "rocking start", "rocking end", "positive start", "positive end")
        w = [number(t, f"{title} in seconds") for t, title in zip(fields, labels)]
        if not 0 <= w[0] < w[1]:
            raise ValueError("Neutral must start at or after zero and end later.")
        if len(w) == 6 and not w[1] <= w[2] <= w[4] < w[5] <= w[3]:
            raise ValueError("Place positive motion inside rocking, after neutral.")
        return w

    def write(self, leg):
        for key in ("markers", "marker_source", "marker_resolution_s", "chapters", "auto_led",
                    "led_roi", "marker_ids", "assignment", "geometry", "action_window_s", "mount_id", "refit"):
            leg.pop(key, None)
        leg["windows"] = self.boundaries()
        leg["window_clock"] = self.clock.get()
        if self.mount.get().strip():
            leg["mount_id"] = self.mount.get().strip()
        if self.refit.get():
            leg["refit"] = True
        if self.role.get() != "Motion only":
            if not (self.cycles.get().isdigit() and int(self.cycles.get()) >= 3 and self.checked.get()
                    and self.positive.get() and self.evidence.get().strip()):
                raise ValueError("Check mount, sign, cycles and evidence or choose Motion only.")
            leg.update(assignment=self.role.get(), geometry=dict(mount_checked=True, positive_verified=True,
                       cycles=int(self.cycles.get()), evidence=self.evidence.get().strip()),
                       action_window_s=[number(t, "the action interval") for t in self.interval])
        if self.mode.get() == "Local only":
            if self.clock.get() == "Video seconds":
                raise ValueError("Video calibration requires a verified camera fit. Use logger seconds for local motion.")
        elif self.mode.get() == "Observed times":
            if not self.source.get().strip():
                raise ValueError("Describe the source of observed times.")
            markers = {}
            for key, _, pts, role in self.markers:
                if pts.get().strip():
                    if key in markers:
                        raise ValueError("Repeated logged marker ID. Inspect the boot or choose Local only.")
                    markers[key] = dict(pts=number(pts, "marker time"), role=role.get())
            leg.update(markers=markers, marker_source=self.source.get().strip(),
                       marker_resolution_s=number(self.resolution, "observation resolution in seconds"))
        else:
            leg["chapters"] = [chapter.value() for chapter in self.chapters]


class Chapter:
    def __init__(self, data):
        self.file = tk.StringVar(value=data.get("file", ""))
        self.offset = tk.StringVar(value=data.get("offset_s", ""))
        self.auto = tk.BooleanVar(value="led_roi" in data)
        self.roi = tk.StringVar(value=", ".join(map(str, data.get("led_roi", []))))
        self.ids = tk.StringVar(value=", ".join(map(str, data.get("marker_ids", []))))
        self.frames = {}
        for key, obs in data.get("frames", {}).items():
            if isinstance(obs, int):
                obs = dict(frame=obs)
            self.frames[str(key)] = tk.StringVar(value=obs["frame"]), tk.StringVar(value=obs.get("role") or "auto")

    def show(self, parent, base, videos, markers, index, redraw, remove):
        line = row(parent)
        item(line, f"Chapter {index+1}")
        field(line, self.file, options=videos, expand=True)
        if index:
            button(line, "Remove", remove)
        line = row(parent)
        item(line, "Offset (s)")
        field(line, self.offset)
        ttk.Checkbutton(line, text="Detect LED", variable=self.auto, command=redraw).pack(side="left")
        if self.auto.get():
            line = row(parent)
            item(line, "LED rectangle")
            field(line, self.roi, expand=True)
            button(line, "Select LED on frame…", lambda: self.pick(base, parent))
            line = row(parent)
            item(line, "IDs in order, comma separated")
            field(line, self.ids, expand=True)
        else:
            label(parent, "First-lit frame numbers start at 0. Leave unused markers blank.", "Sub.TLabel")
            for key, t, _, _ in markers:
                if key not in self.frames:
                    self.frames[key] = tk.StringVar(), tk.StringVar(value="auto")
                frame, role = self.frames[key]
                line = row(parent)
                item(line, f"{key}   {t:.5f} s", "Data.TLabel", 18)
                item(line, "Frame")
                field(line, frame, 8)
                field(line, role, 6, ["auto", "fit", "check"])
                button(line, "Find frame", lambda target=frame: self.pick(base, parent, target))

    def pick(self, base, parent, target=None):
        from app import pick_led
        if not self.file.get():
            raise ValueError("Choose a chapter first.")
        pick_led(parent.winfo_toplevel(), base / self.file.get(),
                 self.roi.set if target is None else target.set, frame_only=target is not None)

    def value(self):
        if not self.file.get():
            raise ValueError("Choose an original chapter.")
        chapter = dict(file=self.file.get(), offset_s=number(self.offset, "the chapter offset"))
        if self.auto.get():
            coords = [x.strip() for x in self.roi.get().split(",")]
            if len(coords) != 4 or not all(x.isdigit() for x in coords):
                raise ValueError("Select an LED rectangle on a frame.")
            chapter.update(led_roi=list(map(int, coords)),
                           marker_ids=[x.strip() for x in self.ids.get().split(",") if x.strip()])
        else:
            chapter["frames"] = {}
            for key, (frame, role) in self.frames.items():
                if frame.get().strip():
                    if not frame.get().isdigit():
                        raise ValueError("Enter a whole frame number for each selected marker.")
                    n = int(frame.get())
                    chapter["frames"][key] = n if role.get() == "auto" else dict(frame=n, role=role.get())
        return chapter

