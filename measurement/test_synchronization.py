"""Clock evidence, genuine source frames from a synthetic camera, and negative controls."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import imageio_ffmpeg
import numpy as np

from engine import timing, to_source, validate_configuration, Samples
from markers import logged_edges
from pipeline import HERE, digest, run
from package_check import validate
from exchange import put
from synchronization import checked_alignment, observations, check_camera_origin
from test_exchange import SOURCE, rows
from video import index_clip


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


class SyncReview(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.job = load(HERE/'example-exchange.json')
        del self.job['legs']['L']
        self.leg = self.job['legs']['R']
        self.video = SOURCE/'synthetic-camera.mp4'

    def export(self, name):
        return run(self.job, HERE, self.root/name, lambda _:None, standalone=True)['legs']['R']

    def test_original_frames_and_manual_roundtrip(self):
        self.job['video'] = str(self.video)
        self.leg.update(auto_led=True, led_roi=[66,23,14,14])
        detected = self.export('auto')
        fit = detected['alignment']
        self.assertEqual(fit['withheld'], 1)
        self.assertAlmostEqual(fit['drift_ppm'], -67, delta=.02)
        markers = detected['marker_observations']
        self.assertEqual([m['frame'] for m in markers.values()], [14,3687,7155])
        self.assertEqual(fit['resolution_s'], .02)
        original = self.leg['windows']
        self.leg.update(auto_led=False, window_clock='Video seconds',
                        windows=[to_source(t,fit) for t in original],
                        chapters=[dict(file=str(self.video), frames={k:m['frame'] for k,m in markers.items()})])
        manual = self.export('manual')
        self.assertEqual(manual['alignment'], fit)
        np.testing.assert_allclose(manual['windows_mcu_s'], original)
        for path in ['motion.csv','events.csv']:
            self.assertEqual(digest(self.root/'auto/exchange/R'/path), digest(self.root/'manual/exchange/R'/path))
        folder = self.root/'manual'
        cal = load(folder/'exchange/R/calibration.json')
        self.assertEqual(cal['window_evidence']['observed_s'], self.leg['windows'])
        self.assertEqual(cal['window_evidence']['reference'], self.job['reference'])
        self.job = load(folder/'settings.json')
        self.export('reopen')
        self.assertEqual(digest(folder/'R-motion.f32'), digest(self.root/'reopen/R-motion.f32'))

    def test_rehashed_camera_evidence(self):
        self.leg['chapters'] = [dict(file=str(self.video), frames=dict(start=14, check=3687, end=7155))]
        self.export('camera')
        root = self.root/'camera/exchange'
        manifest = load(root/'manifest.json')
        path = root/'R/clocks.json'
        original = path.read_bytes()
        for field, value in [('source_pts_s', 74), ('frame', 7200), ('chapter', -1),
                             ('resolution_s', .04), ('elapsed_s', 71)]:
            with self.subTest(field=field):
                data = json.loads(original)
                data['markers']['check'][field] = value
                put(path, data)
                manifest['sha256']['R/clocks.json'] = digest(path)
                put(root/'manifest.json', manifest)
                with self.assertRaisesRegex(ValueError, 'camera'):
                    validate(root)

    def test_split_original_and_camera_stop(self):
        chapters = []
        for i,(start,length,frames) in enumerate([(0,70,dict(start=14)),(70,74,dict(check=187,end=3655))]):
            clip = self.root/f'{i}.mp4'
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-nostdin',
                            '-ss',str(start),'-i',str(self.video),'-t',str(length),'-an',
                            '-c:v','libx264','-preset','ultrafast',str(clip)],check=True)
            chapters.append(dict(file=str(clip),offset_s=start,frames=frames))
        self.leg['chapters'] = chapters
        report = self.export('split')
        self.assertIsNotNone(report['alignment'], report['sync_issue'])
        check = report['marker_observations']['check']
        self.assertEqual(check['chapter'], 1)
        self.assertAlmostEqual(check['pts'], 73.74)
        chapters[1]['offset_s'] += 1
        local = self.export('stop')
        self.assertIsNone(local['alignment'])
        self.assertIn('continuous', local['sync_issue'])
        self.assertEqual(digest(self.root/'stop/R-motion.f32'),digest(self.root/'split/R-motion.f32'))

    def test_variable_cadence(self):
        index = self.root/'index.csv'
        ticks = [1000,1020,1055,1070,1090]
        with patch('video.frames',return_value=[(i,t,t/1000) for i,t in enumerate(ticks)]):
            index_clip('simulated', index)
        _, m = next(observations(index, {'start':2}, 1, 20))
        self.assertEqual(m['resolution_s'], .035)
        self.assertAlmostEqual(m['pts'], 20.055)
        with self.assertRaisesRegex(ValueError,'distinct'):
            list(observations(index, {'start':2,'end':2}, 1, 20))
        with self.assertRaisesRegex(ValueError,'outside'):
            list(observations(index, {'start':10}, 1, 20))

    def test_failed_holdout_and_local_fallback(self):
        self.leg['markers']['check']['pts'] += .2
        report = self.export('local')
        self.assertIsNone(report['alignment'])
        self.assertIn('residual', report['sync_issue'])
        events = rows(self.root/'local/exchange/R/events.csv')
        self.assertTrue(events)
        self.assertTrue(all(not e['candidate'] and not e['uncertainty_s'] for e in events))
        self.leg['window_clock'] = 'Video seconds'
        with self.assertRaisesRegex(ValueError,'Cannot convert'):
            self.export('bad')
        self.assertFalse((self.root/'bad').exists())
        self.leg['markers']['check']['pts'] -= .2
        self.leg['windows'][0] = 0
        with self.assertRaisesRegex(ValueError,'outside checked'):
            self.export('extrapolation')
        self.job['reference_kind'] = 'racebox'
        with self.assertRaisesRegex(ValueError,'camera reference'):
            self.export('wrong-clock')

    def test_ambiguous_and_missing_observations(self):
        folder = SOURCE/'R'
        sensors,_ = timing(folder, {}, (0,1), independent=True)
        reports = {k:f.report() for k,f in sensors.items()}
        edges = logged_edges(folder)
        for invalid in [edges+edges[:1],edges[:-1],[]]:
            with self.assertRaises(ValueError):
                checked_alignment(invalid,self.leg,reports,'clock')
        with self.assertRaisesRegex(ValueError,'uncertainty'):
            checked_alignment(edges,dict(self.leg,marker_resolution_s=.05),reports,'clock')
        self.leg['markers']['check']['pts'] = .28
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            checked_alignment(edges,self.leg,reports,'clock')

    def test_fresh_neutral_and_refit(self):
        self.leg['mount_id'] = 'fixture'
        self.export('fresh')
        self.leg.update(profile=str(self.root/'fresh/R-profile.json'),windows=self.leg['windows'][:2])
        self.export('reused')
        self.leg['refit'] = True
        with self.assertRaisesRegex(ValueError,'Mount changed'):
            self.export('refit')
        self.leg.update(refit=False,mount_id='other')
        with self.assertRaisesRegex(ValueError,'Mount changed'):
            self.export('changed')
        self.leg.update(mount_id='fixture',windows=[6,9])
        with self.assertRaisesRegex(ValueError,'Stationary'):
            self.export('moving')

    def test_action_after_calibration_only(self):
        self.leg.update(action_window_s=[0,60])
        with self.assertRaisesRegex(ValueError,'after calibration'):
            self.export('invalid')

    def test_cancel_before_publish(self):
        from threading import Event
        stop = Event()
        with self.assertRaises(InterruptedError):
            run(self.job,HERE,self.root/'cancel',lambda _:None,standalone=True,
                cancel=stop,prepublish=lambda _:stop.set())
        self.assertFalse(list(self.root.iterdir()))

    def test_capture_contract_and_unpaired_pulses(self):
        meta = load(SOURCE/'R/meta.json')
        validate_configuration(meta)
        for key, value in [('raw_axes',['y','x','z']),('gyro_range_dps',500),('accel_odr_hz',200)]:
            broken = load(SOURCE/'R/meta.json')
            broken['config']['shoe'][key] = value
            with self.assertRaisesRegex(ValueError,'Unsupported shoe'):
                validate_configuration(broken)
        first = (SOURCE/'R/events.jsonl').read_text().splitlines()[0]
        (self.root/'events.jsonl').write_text(first)
        self.assertEqual(len(logged_edges(self.root)), 1)
        with self.assertRaisesRegex(ValueError,'fall'):
            logged_edges(self.root,require_complete=True)

    def test_missing_fresh_and_flagged_gap(self):
        stream = Samples(self.root,'shoe',{}, {})
        a = np.zeros((6,10))
        a[:,0] = np.arange(6)/100
        a[:,7] = [1,1,0,1,9,1]
        a[:,8] = np.arange(6)
        stream.pending = a
        _, good = stream.grid(np.arange(5)/100 + .005)
        self.assertEqual(good.tolist(), [True,False,False,False,True])

    def test_shared_camera_origin(self):
        first = dict(sha256='a',offset_s=0,duration=20)
        check_camera_origin([first],[first])
        check_camera_origin([first],[dict(first,sha256='b',offset_s=20)])
        with self.assertRaisesRegex(ValueError,'overlap'):
            check_camera_origin([first],[dict(first,sha256='b')])
        with self.assertRaisesRegex(ValueError,'different offsets'):
            check_camera_origin([first],[dict(first,offset_s=.1)])
