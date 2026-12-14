"""Hysteretic motion candidates. No inference of contact or effort."""
import csv

from engine import Detector


class Excursion(Detector):
    """Use neutral hysteresis plus a dwell-qualified reversal from each extremum."""
    def __init__(self, *thresholds):
        super().__init__(*thresholds)
        self.extreme = self.pending = None
        self.rising = True

    def feed(self, t, angle):
        previous = self.last
        if previous and not 0 < t-previous[0] <= .030:
            self.phase = self.cross = self.last = None
        neutral = super().feed(t, angle)
        if neutral or not self.phase:
            self.extreme, self.pending, self.rising = angle, None, True
            return neutral
        sign = 1 if self.rising else -1
        if sign*(angle-self.extreme) > 0:
            self.extreme = angle
        level = self.extreme-sign*self.on
        if sign*(angle-level) > 0:
            self.pending = None
        elif self.pending is None:
            x, a = previous
            self.pending = x+(t-x)*(level-a)/(angle-a)
        if self.pending is not None and t-self.pending+1e-9 >= self.dwell:
            event = ('release' if self.rising else 'reapply', self.pending, t)
            self.rising = not self.rising
            self.extreme, self.pending = angle, None
            return event


def label(role, kind):
    if role == 'brake':
        return dict(onset='brake_onset', release='brake_release',
                    reapply='brake_reapplication', **{'return':'brake_neutral'})[kind]
    return dict(onset='throttle_return', release='lift',
                reapply='throttle_reapplication', **{'return':'throttle_neutral'})[kind]


def detect(dest, settings, alignment, origin, samples):
    role = settings.get('assignment')
    geometry = settings.get('geometry')
    qualified = role in ('throttle','brake') and isinstance(geometry,dict) and (
        geometry.get('positive_verified') is True and geometry.get('mount_checked') is True
        and type(geometry.get('cycles')) is int and geometry['cycles'] >= 3
        and isinstance(geometry.get('evidence'),str) and geometry['evidence'].strip())
    window = settings.get('action_window_s', [])
    qualified = bool(qualified and isinstance(window, (list,tuple)) and len(window)==2
                     and all(type(v) in (int,float) for v in window)
                     and 0 <= window[0] < window[1] < float('inf'))
    detector = Excursion(*settings.get('event_thresholds',[3.,1.5,.04]))
    intervals = []
    state = start = last = None
    was_supported = False

    def close():
        if state is not None and last-start >= detector.dwell:
            u = alignment['uncertainty_s']
            a,b = [(origin+x)*alignment['slope']+alignment['offset_s'] for x in (start,last)]
            if b-a > 2*u:
                intervals.append((a+u,b-u,state))

    with (dest/'events.csv').open('w', newline='', encoding='utf8') as out:
        w = csv.writer(out)
        w.writerow(['kind','crossing_s','confirmed_s','candidate','direction','confirmation_deg',
                    'confidence','valid','uncertainty_s'])
        for t,angle in samples:
            if qualified and not window[0] <= t <= window[1]:
                angle = float('nan')
            supported = bool(alignment and alignment['low'] <= origin+t <= alignment['high'])
            if supported != was_supported:
                # A reversal or dwell cannot inherit state across a clock boundary.
                detector.feed(t, float('nan'))
                was_supported = supported
            event = detector.feed(t, angle)
            if event:
                kind, crossing, confirmed = event
                mapped = supported and origin+crossing >= alignment['low']
                w.writerow([kind,crossing,confirmed,label(role,kind) if qualified and mapped else '',
                            'positive' if kind in ('onset','reapply') else 'negative',angle,
                            'candidate' if qualified and mapped else 'motion_only',1,
                            alignment['uncertainty_s'] if mapped else ''])
            new = None
            if supported and qualified and detector.phase is not None:
                if angle <= detector.off:
                    new = False
                elif angle >= detector.on:
                    new = True
            if new != state:
                close()
                state, start = new, t
            last = t
        close()
    return (role, intervals) if qualified and alignment else (None, [])


def joint(left, right):
    """Intersect uncertainty-trimmed states only in one supported reference."""
    if {left[0],right[0]} != {'brake','throttle'}:
        return
    i = j = 0
    while i < len(left[1]) and j < len(right[1]):
        a,b,s = left[1][i]
        c,d,r = right[1][j]
        if s == r and min(b,d) > max(a,c):
            yield ('overlap_candidate' if s else 'coasting_candidate', max(a,c), min(b,d))
        if b <= d:
            i += 1
        else:
            j += 1
