"""Exercise the native outing controls against synthetic boots and the real writer."""
import gc
import shutil
import subprocess
import sys
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from desktop import Desk, HERE
from desktop_review import read_json
import package_check
from app import pick_led

SOURCE = HERE / "artifacts" / "outing"


class Desktop(unittest.TestCase):
    def setUp(self):
        gc.collect()
        folder = HERE / "user-data"
        folder.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=folder)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Requires a graphical session with Tcl/Tk. {exc}")
        self.root.withdraw()
        self.app = Desk(self.root, self.base)
        self.addCleanup(self.app.close)
        self.errors = []
        self.root.report_callback_exception = lambda kind, value, trace: self.errors.append(value)

    def wait(self, expected):
        deadline = time.monotonic() + 120
        while self.app.busy and time.monotonic() < deadline:
            self.root.update()
            time.sleep(.01)
        self.assertFalse(self.app.busy)
        self.assertFalse(self.errors, self.errors)
        self.assertEqual(self.app.screen, expected, self.app.status.get())

    def test_demo_and_publication_boundary(self):
        a = self.app
        a.demo.invoke()
        self.wait(a.calibrate)
        a.next.invoke()
        self.assertEqual(a.value()["legs"]["R"]["windows"], read_json(HERE/"example-exchange.json")["legs"]["R"]["windows"])
        a.theme.invoke()
        a.next.invoke()
        self.wait(a.quality)
        self.assertTrue(a.manifest["synthetic"])
        self.assertEqual(set(a.review), {"L", "R"})
        self.assertGreater(a.joint, 0)
        self.assertFalse(a.destination.exists())
        a.next.invoke()
        self.wait(a.quality)
        self.assertEqual(a.out, a.destination)
        published = package_check.validate(a.out / "exchange")
        cli = self.base / "cli"
        subprocess.run([sys.executable, "-B", str(HERE/"outing_cli.py"), "export",
                        str(HERE/"example-exchange.json"), str(cli)], capture_output=True, check=True)
        # Both manifests bind every table, including the local grid and invalid reasons.
        self.assertEqual(published, package_check.validate(cli / "exchange"))
        with patch("desktop.os.startfile", create=True) as launch:
            a.next.invoke()
            launch.assert_called_once_with(a.out / "exchange")

    def test_local_save_relink_and_source_change_after_preview(self):
        a = self.app
        source = self.base / "private"
        shutil.copytree(SOURCE/"R", source/"boot")
        a.scan(source)
        self.wait(a.recordings)
        self.assertEqual(a.selection["L"].get(), "")
        a.next.invoke()
        self.wait(a.calibrate)
        for var, t in zip(a.forms["R"].windows, read_json(SOURCE/"job.json")["legs"]["R"]["windows"]):
            var.set(t)
        a.next.invoke()
        a.save()
        self.wait(a.sync)
        path = next((self.base/"outings").glob("*.json"))
        moved = self.base/"moved"
        source.rename(moved)
        a.home()
        a.resume(path)
        self.wait(a.home)
        self.assertTrue(a.relink)
        a.resume(path, moved)
        self.wait(a.calibrate)
        a.next.invoke()
        a.next.invoke()
        self.wait(a.quality)
        self.assertIsNone(a.review["R"]["clock"]["alignment"])
        self.assertEqual(a.joint, 0)
        with (moved/"boot"/"events.jsonl").open("ab") as file:
            file.write(b"!")
        a.next.invoke()
        self.wait(a.quality)
        self.assertIsNone(a.out)
        self.assertFalse(a.destination.exists())
        self.assertIn("changed", a.status.get())
        a.home()
        a.scan(moved)
        self.wait(a.recordings)
        self.assertFalse(a.selection["R"].get())

    def test_failed_sync_and_cancel(self):
        a = self.app
        a.demo.invoke()
        self.wait(a.calibrate)
        a.next.invoke()
        a.forms["L"].markers[1][2].set("72")
        a.next.invoke()
        self.wait(a.quality)
        self.assertIsNone(a.review["L"]["clock"]["alignment"])
        self.assertIsNotNone(a.review["R"]["clock"]["alignment"])
        self.assertEqual(a.joint, 0)
        a.back()
        a.next.invoke()
        a.cancel_button.invoke()
        self.wait(a.sync)
        self.assertFalse(a.destination.exists())
        self.assertIsNone(a.stage)

    def test_legacy_led_settings_and_refit(self):
        a = self.app
        a.resume(SOURCE / "job.json")
        self.wait(a.calibrate)
        a.next.invoke()
        a.kind.set("camera")
        a.reference.set("demo-camera")
        form = a.forms["L"]
        self.assertEqual(form.mode.get(), "Camera frames")
        self.assertEqual(a.value()["legs"]["L"]["chapters"][0]["marker_ids"], ["start", "check", "end"])
        form.mode.set("Local only")
        form.clock.set("Video seconds")
        with self.assertRaisesRegex(ValueError, "camera fit"):
            a.value()
        form.clock.set("Logger seconds")
        form.refit.set(True)
        self.assertTrue(a.value()["legs"]["L"]["refit"])

    def test_first_lit_picker(self):
        selected = []
        self.root.deiconify()
        self.root.update()
        pick_led(self.root, SOURCE / "synthetic-camera.mp4", selected.append, frame_only=True)
        self.root.update()
        window = next(child for child in self.root.winfo_children() if isinstance(child, tk.Toplevel))
        keys = {button.cget("text"): button for bar in window.winfo_children()
                for button in bar.winfo_children() if button.winfo_class() == "TButton"}
        for _ in range(7):
            keys["Next"].invoke()
        keys["Previous"].invoke()
        keys["Use frame"].invoke()
        self.assertEqual(selected, [6])
        self.assertFalse(window.winfo_exists())
