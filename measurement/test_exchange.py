import csv
import io
import json
import tempfile
import unittest
import zipfile

import numpy as np
import exchange
from pipeline import HERE, run

SOURCE = HERE/'artifacts/outing'


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


class Exchange(unittest.TestCase):
    def test_clocks(self):
        job = json.loads((HERE/'example-exchange.json').read_text())
        fits = []
        for s,v in job['legs'].items():
            folder = SOURCE/s
            sensors,_ = exchange.timing(folder, {}, (0,1), independent=True)
            reports = {k:f.report() for k,f in sensors.items()}
            for c in reports.values():
                self.assertLess(abs(c['check_residual_us']), 3000)
            edges = exchange.logged_edges(folder)
            fit = exchange.alignment(edges, v, reports, job['reference'])
            self.assertEqual(fit['withheld'], 1)
            self.assertLess(fit['uncertainty_s'], .05)
            fits.append(fit)
            self.assertIsNone(exchange.alignment(edges[:-1], v, reports, 'test'))
            v['markers']['check']['pts'] += .2
            self.assertIsNone(exchange.alignment(edges, v, reports, 'test'))
        self.assertNotEqual(fits[0]['low'],fits[1]['low'])
        self.assertLess(fits[0]['drift_ppm']*fits[1]['drift_ppm'], 0)

    def test_roundtrip(self):
        job = json.loads((SOURCE/'job.json').read_text())
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            dest = HERE/tmp/'result'
            run(job, SOURCE, dest, standalone=True)
            root = dest/'exchange'
            m = exchange.read(root)
            self.assertEqual(set(m['legs']), {'L','R'})
            self.assertTrue(m['synthetic'])
            for side, leg in m['legs'].items():
                d = root/side
                self.assertEqual(leg['sources']['meta.json'], exchange.sha(SOURCE/side/'meta.json'))
                self.assertEqual(leg['calibration_id'], exchange.sha(d/'calibration.json'))
                q = json.loads((d/'quality.json').read_text())
                for stream in q['integrity']['streams']:
                    native = rows((d/stream['file']).with_suffix('.csv'))
                    self.assertEqual(len(native), stream['count'])
                    self.assertAlmostEqual(stream['observed_hz'], 100, delta=2)
                    raw = np.fromfile(SOURCE/side/stream['file'], exchange.AXES, offset=48)
                    for field, key in [('seq','seq'),('tick24','tick'),('mcu_us','us')]:
                        np.testing.assert_array_equal([int(x[field]) for x in native], raw[key])
                self.assertTrue(rows(d/'gaps.csv'))
            job.update(device_only=True, video=None, gps=None, legs={'R':job['legs']['R']})
            run(job, SOURCE, dest/'optional')
            with zipfile.ZipFile(dest/'optional/KartPedal.lvz') as z:
                lvz = list(csv.reader(io.StringIO(z.read('samples/foot.csv').decode())))[1:]
            motion = rows(root/'R/motion.csv')
            self.assertEqual(len(motion), len(lvz))
            for r, v in zip(motion, lvz):
                self.assertEqual(r['valid'], v[3])
                if v[3]=='1':
                    self.assertEqual(np.float32(r['angle_deg']), np.float32(v[1]))
                else:
                    self.assertEqual((r['angle_deg'],r['rate_deg_s']), ('',''))
            run(job, SOURCE, dest/'one', standalone=True)
            self.assertEqual(list(exchange.read(dest/'one/exchange')['legs']), ['R'])
            exchange.put(root/'manifest.json', dict(m, schema='kartpedal/2'))
            with self.assertRaises(ValueError):
                exchange.read(root)


if __name__ == '__main__':
    unittest.main()
