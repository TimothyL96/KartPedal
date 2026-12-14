"""Independently corrupt v1 evidence and regenerate hashes to exercise semantic checks."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import exchange
from package_check import validate
from pipeline import HERE, run


class PackageCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(dir=HERE)
        cls.addClassCleanup(temp.cleanup)
        cls.base = Path(temp.name)
        job = json.loads((HERE/'example-exchange.json').read_text())
        run(job,HERE,cls.base/'demo',lambda _:None,standalone=True)
        job.pop('reference')
        del job['legs']['L']
        run(job,HERE,cls.base/'local',lambda _:None,standalone=True)

    def copy(self, name='demo'):
        self.folder = self.base/self._testMethodName
        shutil.copytree(self.base/name/'exchange',self.folder)
        return validate(self.folder)

    def replace(self, name, value):
        path = self.folder/name
        if isinstance(value,str):
            path.write_text(value, encoding='utf8')
        else:
            exchange.put(path,value)
        m = json.loads((self.folder/'manifest.json').read_text())
        m['sha256'][name] = exchange.sha(path)
        if name.endswith('calibration.json'):
            m['legs'][name[0]]['calibration_id'] = m['sha256'][name]
        exchange.put(self.folder/'manifest.json',m)

    def test_alignment_reproducible(self):
        self.copy()
        name = 'R/clocks.json'
        clocks = json.loads((self.folder/name).read_text())
        clocks['alignment']['offset_s'] += .005
        self.replace(name,clocks)
        with self.assertRaisesRegex(ValueError,'Incorrect clock'):
            validate(self.folder)
        clocks['alignment']['offset_s'] -= .005
        clocks['markers']['check']['pts'] += .1
        self.replace(name,clocks)
        with self.assertRaisesRegex(ValueError,'Unsupported reference'):
            validate(self.folder)

    def test_legacy_resolution(self):
        self.copy()
        name = 'L/clocks.json'
        clocks = json.loads((self.folder/name).read_text())
        del clocks['source'], clocks['marker_resolution_s']
        self.replace(name,clocks)
        self.assertTrue(validate(self.folder)['synthetic'])

    def test_missing_logged_fall(self):
        self.copy()
        name = 'R/anchors.jsonl'
        lines = (self.folder/name).read_text().splitlines(keepends=True)
        for edge in ('fall', 'rise'):
            with self.subTest(missing=edge):
                self.replace(name, ''.join(line for line in lines if json.loads(line).get('edge') != edge))
                with self.assertRaisesRegex(ValueError, 'fall'):
                    validate(self.folder)

    def test_wrong_origin(self):
        self.copy('local')
        name = 'R/clocks.json'
        clocks = json.loads((self.folder/name).read_text())
        clocks['origin_mcu_s'] += 1
        self.replace(name,clocks)
        with self.assertRaisesRegex(ValueError,'origin'):
            validate(self.folder)

    def test_double_conversion(self):
        self.copy()
        name = 'L/calibration.json'
        cal = json.loads((self.folder/name).read_text())
        cal['window_evidence']['observed_s'][0] += .4
        self.replace(name,cal)
        with self.assertRaisesRegex(ValueError,'conversion mismatch'):
            validate(self.folder)

    def test_gap_and_missing_geometry(self):
        self.copy()
        name = 'L/calibration.json'
        cal = json.loads((self.folder/name).read_text())
        cal['geometry']['cycles'] = 2
        self.replace(name,cal)
        with self.assertRaisesRegex(ValueError,'Missing action'):
            validate(self.folder)
        cal['geometry']['cycles'] = 4
        self.replace(name,cal)
        self.replace('intervals.csv','candidate,reference_start_s,reference_end_s\ncoasting_candidate,62,66\n')
        with self.assertRaisesRegex(ValueError,'missing motion'):
            validate(self.folder)

    def test_local_timing_cannot_claim_alignment(self):
        self.copy('local')
        name = 'R/events.csv'
        lines = (self.folder/name).read_text().splitlines()
        lines[1] += '0.02'
        self.replace(name,'\n'.join(lines))
        with self.assertRaisesRegex(ValueError,'Unsupported event timing'):
            validate(self.folder)

    def test_damaged_gap(self):
        self.copy('local')
        self.replace('R/gaps.csv','sensor,epoch,before_us,after_us,reason,lost\nshoe,0,100,99,sequence,3\n')
        with self.assertRaisesRegex(ValueError,'Invalid gap'):
            validate(self.folder)
