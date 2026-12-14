"""Pre-publication checks for the standalone v1 exchange. Also usable after copying."""
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

import exchange

HEADERS = {
    'intervals.csv': 'candidate,reference_start_s,reference_end_s',
    'events.csv': 'kind,crossing_s,confirmed_s,candidate,direction,confirmation_deg,confidence,valid,uncertainty_s',
    'motion.csv': 'elapsed_s,angle_deg,rate_deg_s,valid,reason,confidence',
    'gaps.csv': 'sensor,epoch,before_us,after_us,reason,lost',
    'native': 'epoch,seq,tick24,mcu_us,elapsed_s,flags,clock_valid,ax,ay,az,gx,gy,gz,x_g,y_g,z_g,x_dps,y_dps,z_dps',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def table(path, key=None):
    with path.open(encoding='utf8', newline='') as stream:
        header = HEADERS[key or path.name]
        require(stream.readline().strip() == header, f'Incorrect v1 header in {path.name}')
        yield from stream


def validate(root):
    root = Path(root)
    require(not any(p.is_symlink() or p.is_junction() for p in root.rglob('*')),
            'Keep copies of exchange files together without links')
    m = exchange.read(root)
    legs = m['legs']
    require(legs and set(legs) <= {'L', 'R'} and m['motion_hz'] == 100 and
            type(m['synthetic']) is bool and m['session_id'].strip(), 'Invalid v1 identity or motion grid')
    require(m.get('reference_kind') in (None, 'camera', 'racebox'), 'Unknown reference kind')
    required = {'intervals.csv'}
    boots = set()
    aligned = 0
    for side, leg in legs.items():
        folder = root / side
        require(leg['boot'] and leg['boot'] not in boots and leg['clock_id'] == side+'/'+leg['boot'],
                'Missing, repeated or inconsistent boot ID')
        boots.add(leg['boot'])
        require(m['synthetic'] or not leg['device'].startswith('synthetic-'), 'Lost synthetic label')
        required.update(side+'/'+name for name in ('anchors.jsonl','quality.json','clocks.json',
                                                   'calibration.json','gaps.csv','events.csv','motion.csv'))
        require(required <= m['sha256'].keys(), 'Missing required v1 files')
        def load(name):
            return json.loads((folder/name).read_text(encoding='utf8'))
        cal, quality, clocks = map(load, ('calibration.json','quality.json','clocks.json'))
        require(leg['calibration_id'] == m['sha256'][side+'/calibration.json'] and
                (cal['device'], cal['side']) == (leg['device'], side), 'Calibration identity mismatch')
        fit = clocks['alignment']
        if fit:
            require(m.get('reference') and fit['reference'] == m['reference'] and
                    0 < fit['uncertainty_s'] <= .05 and .98 < fit['slope'] < 1.02 and
                    fit['low'] < fit['high'] and fit['withheld'] >= 1 and 0 <= fit['residual_ms'] <= 50,
                    'Unsupported reference fit')
            aligned += 1
        qc = quality['integrity']
        require(not qc['issues'] and {s['stream'] for s in qc['streams'] if s['count']} == {'shoe','shin'},
                'Incomplete logger')
        require({'meta.json','events.jsonl','blocks.jsonl'} <= leg['sources'].keys() and
                all(re.fullmatch('[0-9a-f]{64}', h) for h in leg['sources'].values()), 'Missing source hashes')
        for stream in qc['streams']:
            source = stream['file']
            require(re.fullmatch(r'imu_(shoe|shin)_e[0-9]+\.bin', source) and source in leg['sources'],
                    'Invalid native source')
            name = Path(source).with_suffix('.csv').name
            required.add(side+'/'+name)
            require(sum(1 for _ in table(folder/name, 'native')) == stream['count'], 'Native row count mismatch')
        counts = Counter()
        for i, line in enumerate(table(folder/'motion.csv')):
            t, a, r, flag, reason, confidence = line.rstrip().split(',')
            require(float(t) == i/100 and reason in exchange.REASONS, 'Invalid time grid or quality code')
            if reason == 'valid':
                require(flag == '1' and confidence == 'estimated' and math.isfinite(float(a))
                        and math.isfinite(float(r)), 'Invalid motion value')
            else:
                require((flag, confidence, a, r) == ('0', 'none', '', ''), 'Missing motion must be blank')
            counts[reason] += 1
        require(counts == Counter(quality['counts']) and counts.total() == leg['rows'] and counts['valid'],
                'Motion and quality counts disagree')
        for name in ('events.csv','gaps.csv'):
            next(table(folder/name), None)
    require(required == m['sha256'].keys(), 'Unexpected or missing tables')
    for row in csv.reader(table(root/'intervals.csv')):
        require(aligned == 2 and row[0] in ('overlap_candidate', 'coasting_candidate') and
                float(row[1]) < float(row[2]), 'Unsupported joint interval')
    return m
