"""Score one-to-one, same-class nearest crossings within 100 ms."""
import json
import tempfile
import unittest

import numpy as np

from actions import Excursion, joint, label
from pipeline import HERE, run
from test_exchange import SOURCE, rows


def metrics(expected, observed, invalid):
    remaining = list(observed)
    errors = []
    for t in expected:
        if remaining:
            x = min(remaining,key=lambda v:abs(t-v))
            if abs(x-t) <= .1:
                remaining.remove(x)
                errors.append(1000*(x-t))
    n = len(errors)
    return dict(precision=n/len(observed) if observed else None, recall=n/len(expected),
                misses=len(expected)-n, false_positives=len(remaining),
                bias_ms=np.mean(errors) if n else None,
                p95_ms=np.percentile(np.abs(errors),95) if n else None,
                drift_ms=errors[-1]-errors[0] if n>=2 else None, invalid_fraction=invalid)


def score(root, truth):
    result = {}
    for side, role in [('L','brake'), ('R','throttle')]:
        d = root/side
        c = json.loads((d/'clocks.json').read_text())
        fit = c['alignment']
        def reference(t):
            return (float(t)+c['origin_mcu_s'])*fit['slope']+fit['offset_s']
        events = rows(d/'events.csv')
        motion = [r for r in rows(d/'motion.csv') if 30<=reference(r['elapsed_s'])<142]
        invalid = sum(r['valid']=='0' for r in motion)/len(motion)
        t, g = truth['time'], truth[side]
        for kind,level in [('onset',3),('release',max(g[t>=30])-3),('return',1.5)]:
            up = kind=='onset'
            idx = np.flatnonzero((g[:-1]<level)&(g[1:]>=level) if up else
                                 (g[:-1]>level)&(g[1:]<=level))
            expected = [t[i]+.01*(level-g[i])/(g[i+1]-g[i]) for i in idx if 30<=t[i]<142]
            key = label(role,kind)
            actual = [reference(e['crossing_s']) for e in events if e['candidate']==key]
            result[key] = metrics(expected,actual,invalid)
    return result


class Actions(unittest.TestCase):
    def test_partial(self):
        d = Excursion()
        t = np.arange(0,3,.01)
        angles = np.interp(t,[0,.2,.6,1,1.4,1.8,2.2,2.6],[0,0,12,12,6,6,10,0])
        events = [e for x,a in zip(t,angles) if (e:=d.feed(x,a))]
        self.assertEqual([e[0] for e in events],['onset','release','reapply','release','return'])
        self.assertTrue(all(.04-1e-8<=b-a<.051 for _,a,b in events))
        self.assertAlmostEqual(events[2][1],2.1)
        # Independent analytic crossings over twenty repeats.
        d = Excursion()
        reported = []
        for i in range(20):
            for x,a in zip(t,angles):
                e = d.feed(3*i+x,a)
                if e and e[0]=='reapply':
                    reported.append(e[1])
        r = metrics([3*i+2.1 for i in range(20)],reported,0)
        self.assertEqual((r['precision'],r['recall']),(1,1))
        self.assertLess(r['p95_ms'],1e-8)
        self.assertEqual(label('brake',events[2][0]),'brake_reapplication')
        for values in ([0,5,5,np.nan,6,6,6,6,6], [0,4,4,2,2,2,2], [0]*200):
            d = Excursion()
            self.assertFalse(any(d.feed(i/100,v) for i,v in enumerate(values)))
        self.assertFalse(list(joint((None,[]),('brake',[(0,1,True)]))))
        self.assertFalse(list(joint(('throttle',[(1,2,True)]),('brake',[(0,1,True)]))))

    def test_scoring(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            root = HERE/tmp/'out'
            run(json.loads((HERE/'example-exchange.json').read_text()), HERE, root, standalone=True)
            report = score(root/'exchange',np.load(SOURCE/'truth-validation-only.npz'))
            print(json.dumps(report,indent=2))
            for r in report.values():
                self.assertGreaterEqual(r['recall'],.95)
                self.assertEqual(r['precision'],1)
                self.assertLess(r['p95_ms'],50)
            intervals = rows(root/'exchange/intervals.csv')
            self.assertEqual({i['candidate'] for i in intervals},{'overlap_candidate','coasting_candidate'})
            self.assertFalse(any(float(i['reference_start_s'])<63.6<float(i['reference_end_s']) for i in intervals))


if __name__ == '__main__':
    unittest.main()
