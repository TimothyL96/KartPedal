"""Private outing folder, CLI, and recovery tests using copied synthetic boots."""
import contextlib
import io
import errno
import hashlib
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import outing
import outing_cli
from package_check import validate
from pipeline import HERE

SOURCE = HERE/'artifacts/outing'


class Outing(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base/'private'
        self.boot = self.root/'stint 1/L'
        shutil.copytree(SOURCE/'L', self.boot)
        self.settings = self.base/'session.json'
        self.out = self.base/'output'

    def job(self):
        j = outing.prepare(self.root, {'L':'stint 1/L'})
        j['legs']['L']['windows'] = [1.199978,4.399806,4.949776,10.599471,4.949776,5.219761]
        return j

    def test_discovery(self):
        inventory = outing.discover(SOURCE)
        self.assertEqual({b['side'] for b in inventory['boots']}, {'L','R'})
        self.assertEqual(inventory['gps'], ['synthetic-racebox.csv'])
        self.assertEqual(inventory['videos'], ['synthetic-camera.mp4'])
        self.assertTrue(all(len(b['markers'])==3 for b in inventory['boots']))
        shutil.copytree(self.boot, self.root/'stint 2/L')
        (self.root/'unassigned').mkdir()
        (self.root/'unassigned/events.jsonl').touch()
        found = outing.discover(self.root)
        self.assertEqual(len(found['boots']), 3)
        self.assertTrue(all(b['issues'] for b in found['boots']))
        with self.assertRaisesRegex(ValueError, 'recorded as'):
            outing.prepare(self.root, {'R':'stint 1/L'})
        with self.assertRaisesRegex(ValueError, 'inside'):
            outing.prepare(self.root, {'L':'..'})

    def test_relink(self):
        job = self.job()
        outing.save_job(job, self.root, self.settings)
        with self.assertRaises(ValueError):
            outing.save_job(job, self.root, self.settings)
        moved = self.base/'moved'
        self.root.rename(moved)
        self.assertEqual(outing.load_job(self.settings, moved), (job,moved))
        with (moved/'stint 1/L/events.jsonl').open('ab') as f:
            f.write(b'!')
        with self.assertRaisesRegex(ValueError,'changed'):
            outing.load_job(self.settings, moved)
        self.assertTrue(outing.discover(moved)['boots'][0]['issues'])

    def test_wrong_settings(self):
        for invalid in ([], {}, {'legs':{'L':{}}}):
            self.settings.write_text(json.dumps(invalid))
            with self.assertRaisesRegex(ValueError, 'saved outing'):
                outing.load_job(self.settings)
        job = self.job()
        del job['fingerprints']
        self.settings.write_text(json.dumps(dict(job, outing_version=1)))
        with self.assertRaisesRegex(ValueError, 'hashes'):
            outing.load_job(self.settings)

    def test_legacy(self):
        legacy = json.loads((SOURCE/'job.json').read_text())
        for leg in legacy['legs'].values():
            leg['directory'] = str(SOURCE/leg['directory'])
        legacy['video'] = str(SOURCE/legacy['video'])
        legacy['gps']['file'] = str(SOURCE/legacy['gps']['file'])
        self.settings.write_text(json.dumps(legacy))
        job, base = outing.load_job(self.settings)
        self.assertEqual(base, SOURCE)
        self.assertEqual(job['legs']['R']['directory'], 'R')
        self.assertEqual(job['gps']['file'], 'synthetic-racebox.csv')
        self.assertTrue(job['fingerprints'])
        outing.validate_job(job, base)

    def test_safety(self):
        job = self.job()
        with patch('outing.shutil.disk_usage') as usage:
            usage.return_value.free = 10
            with self.assertRaisesRegex(ValueError,'disk space'):
                outing.export(job, self.root, self.out)
        other = self.root/'other'
        shutil.copytree(SOURCE/'R', other)
        with self.assertRaisesRegex(ValueError, 'outside'):
            outing.save_job(job, self.root, other/'new.json')
        with self.assertRaisesRegex(ValueError, 'outside'):
            outing.validate_job(job, self.root, other/'derived'/'new')
        self.settings.touch()
        for dest in (self.boot/'new', self.base, self.settings/'file', HERE.parent.parent/'outside'):
            with self.assertRaises(ValueError):
                outing.validate_job(job, self.root, dest)
        for invalid in (dict(grid_hz=50),dict(gps=dict(file='x', unit='knots'))):
            with self.assertRaises(ValueError):
                outing.validate_job(dict(job,**invalid), self.root)
        for invalid in (dict(windows=[0,1]),dict(window_clock='ms'),dict(marker_resolution_s=20),
                        dict(markers={'x':dict(pts=float('nan'),role='fit')}),dict(event_thresholds=[1,3,.04])):
            with self.assertRaises(ValueError):
                outing.validate_job(dict(job,legs={'L':dict(job['legs']['L'],**invalid)}),self.root)
        self.assertFalse(self.out.exists())

    def test_cancel_and_changed_source_before_publication(self):
        job = self.job()
        cancel = threading.Event()
        with self.assertRaises(InterruptedError):
            outing.export(job, self.root, self.out, lambda msg: cancel.set(), cancel)
        self.assertFalse(self.out.exists())
        def change(message):
            if 'Checking originals' in message:
                with (self.boot/'events.jsonl').open('ab') as f:
                    f.write(b'!')
        with self.assertRaisesRegex(ValueError,'changed'):
            outing.export(job, self.root, self.out, change)
        self.assertFalse(self.out.exists())
        self.assertFalse(list(self.base.glob('.kartpedal-*')))

    def test_camera_hash_cancel_and_disk_failure(self):
        camera = self.root/'original.mp4'
        camera.write_bytes(bytes(5 * 1024 * 1024))
        job = dict(self.job(), video=camera.name)
        stop = threading.Event()
        with patch.object(stop, 'is_set', side_effect=[False,True]):
            with self.assertRaises(InterruptedError):
                outing.pipeline.digest(camera, stop)
        self.assertEqual(outing.pipeline.digest(camera), hashlib.sha256(camera.read_bytes()).hexdigest())
        # Fail after staging begins, even though preflight reported adequate space.
        with patch('exchange.publish', side_effect=OSError(errno.ENOSPC,'disk full')):
            with self.assertRaisesRegex(OSError,'disk full'):
                outing.export(job,self.root,self.out,lambda _:None)
        self.assertFalse(self.out.exists())
        self.assertFalse(list(self.base.glob('.kartpedal-*')))
        self.assertEqual(self.job()['fingerprints'], job['fingerprints'])

    def test_headless_cancel(self):
        signal = self.base/'cancel'
        signal.touch()
        with self.assertRaises(SystemExit) as failure, contextlib.redirect_stderr(io.StringIO()):
            outing_cli.main(['scan',str(self.root),'--cancel-file',str(signal)])
        self.assertEqual(failure.exception.code,130)
        signal.unlink()
        self.assertTrue(outing.discover(self.root)['decisions'])

    def test_one_leg_commands_and_missing_table(self):
        job = self.job()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            outing_cli.main(['prepare',str(self.root),str(self.settings),'--left','stint 1/L',
                             '--windows','L','logger',*map(str,job['legs']['L']['windows'])])
            outing_cli.main(['export',str(self.settings),str(self.out)])
            outing_cli.main(['verify',str(self.out/'exchange')])
        self.assertEqual(outing.load_job(self.out/'settings.json')[0],job)
        root = self.out/'exchange'
        m = validate(root)
        self.assertTrue(m['synthetic'])
        self.assertEqual(list(m['legs']), ['L'])
        self.assertIsNone(json.loads((root/'L/clocks.json').read_text())['alignment'])
        (root/'L/events.csv').unlink()
        m['sha256'].pop('L/events.csv')
        (root/'manifest.json').write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError,'Missing'):
            validate(root)
