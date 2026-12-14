"""Controlled estimator inputs in calibrated pivot coordinates."""
import unittest

import numpy as np
from engine import Detector, estimate, clock_fit, from_source, to_source


class Controls(unittest.TestCase):
    def test_whole_leg(self):
        t = np.arange(6000)/100
        common = np.zeros((len(t),6))
        common[:,2] = 1
        # Whole-leg rocking, chassis translation and above-GPS-band vibration.
        common[:,4] = np.sin(2*t)
        common[:,3] = .3*np.cos(t)
        common[:,0] = .25*np.sin(t)
        common[:,2] += .12*np.sin(2*np.pi*23*t)
        common[800:1000,2] = 1.5
        common[1800:1804,2] = 2.1
        shoe = common.copy()
        shoe[2500:2503,0] += 1.1  # brief cable tug
        shoe[3000:3400,2] += .1  # bracing at fixed angle
        ok = np.ones(len(t),bool)
        ok[4000:4004] = False  # cable interruption
        angles, _, why = estimate(shoe,common,ok,np.zeros(16),.01,True)
        self.assertLess(np.nanmax(abs(angles)), .5)
        detector = Detector()
        self.assertFalse(any(detector.feed(x,y) for x,y in zip(t,angles)))
        self.assertTrue(why[4000:4030].all())
        self.assertGreater(np.isfinite(angles).mean(), .97)
        # A large off-axis slip must break lock. Sagittal slip can mimic action.
        shoe[4500:4550,3] += 1.
        _, _, why = estimate(shoe,common,ok,np.zeros(16),.01,True)
        self.assertIn(3, why[4500:4550])

    def test_independent_endurance_clocks(self):
        times = np.arange(13501)
        for start,ppm in ((1.3,87), (5.7,-104)):
            local = start + times*(1+ppm/1e6)
            fit = clock_fit([(local[i],times[i],role) for i,role in
                             [(0,'fit'),(6900,'check'),(-1,'fit')]])
            np.testing.assert_allclose(to_source(local,fit),times,atol=1e-8)
            np.testing.assert_allclose(from_source(times,fit),local)


if __name__ == '__main__':
    unittest.main()
