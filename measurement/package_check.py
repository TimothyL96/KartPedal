"""Pre-publication checks for the standalone v1 exchange. Also usable after copying."""
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

import actions
import exchange
from engine import from_source, validate_configuration
from markers import read_edges
from synchronization import check_camera_origin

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


def check_camera(clocks, kind):
    """Check frame evidence without assuming constant cadence or opening original media."""
    chapters = clocks.get('camera_evidence', [])
    markers = clocks['markers'].values()
    if not chapters:
        require(not any('chapter' in m for m in markers), 'Missing camera chapter evidence')
        return
    require(kind == 'camera', 'Wrong clock for camera observations')
    seen = set()
    end = None
    for c in chapters:
        offset, period = c['offset_s'], c['frame_period_s']
        require(re.fullmatch('[0-9a-f]{64}', c['sha256']) and c['sha256'] not in seen
                and type(c['frames']) is int and c['frames'] >= 2
                and math.isfinite(offset) and (end is None or abs(offset-end) <= .001)
                and 0 < period <= c['max_frame_interval_s'] <= max(.05, 3*period)
                and c['first_pts'] < c['last_pts']
                and abs(c['duration'] - (c['last_pts']-c['first_pts']+period)) <= 1e-8,
                'Invalid or discontinuous camera chapter')
        seen.add(c['sha256'])
        end = offset + c['duration']
    previous = (-1, -1)
    for m in sorted(markers, key=lambda m: m['pts']):
        index, frame = m['chapter'], m['frame']
        require(type(index) is int and 0 <= index < len(chapters), 'Unknown camera chapter')
        c = chapters[index]
        require(type(frame) is int and 0 < frame < c['frames'] and (index, frame) > previous
                and 0 < m['resolution_s'] <= c['max_frame_interval_s'] + 1e-8
                and c['first_pts'] < m['source_pts_s'] <= c['last_pts'] + 1e-8
                and abs(m['source_pts_s'] - c['first_pts'] - m['elapsed_s']) <= 1e-8
                and abs(m['elapsed_s'] + c['offset_s'] - m['pts']) <= 1e-8,
                'Inconsistent camera frame or presentation timestamp')
        previous = index, frame
    require(clocks['marker_resolution_s'] == max(m['resolution_s'] for m in markers),
            'Incorrect camera marker resolution')


def check_fit(folder, clocks, reference):
    """Reproduce the producer fit for verification without changing any timestamps."""
    fit = clocks['alignment']
    if fit is None:
        return
    require(reference and fit['reference'] == reference, 'Missing or mismatched reference ID')
    with (folder/'anchors.jsonl').open(encoding='utf8') as stream:
        edges = read_edges(stream, require_complete=True)
    sensors = clocks['sensors']
    require(all(0 <= s['max_residual_us'] <= s['uncertainty_us'] and
                s['low_us'] < s['check_mcu_us'] < s['high_us'] for s in sensors.values()),
            'Unverified sensor timing')
    # Early v1 files recorded resolution only inside alignment. Verify those
    # values without adding metadata to the original exchange.
    if 'source' not in clocks and 'marker_resolution_s' not in clocks:
        settings = dict(clocks, marker_source='legacy source unspecified', marker_resolution_s=fit['resolution_s'])
    else:
        settings = dict(clocks, marker_source=clocks['source'])
    expected = exchange.alignment(edges, settings, sensors, reference)
    require(expected is not None, 'Unsupported reference fit')
    for key, value in expected.items():
        if key == 'residuals_s':
            require(value.keys() == fit[key].keys() and all(
                math.isclose(t,fit[key][k],abs_tol=1e-8) for k,t in value.items()), 'Marker residual mismatch')
        elif key != 'reference':
            require(math.isclose(fit[key],value,abs_tol=1e-8,rel_tol=1e-11), 'Incorrect clock '+key)


def check_calibration(cal, clocks):
    validate_configuration(cal)
    evidence = cal.get('window_evidence')
    if not evidence:  # Original v1 packages only carried the converted windows.
        return
    windows = evidence['observed_s']
    if evidence['clock'] == 'Video seconds':
        fit = clocks['alignment']
        require(fit and evidence['reference'] == fit['reference'], 'Missing calibration clock')
        windows = [from_source(t, fit) for t in windows]
        require(all(fit['low'] <= t <= fit['high'] for t in windows), 'Unsupported calibration span')
    else:
        require(evidence['clock'] == 'Logger seconds', 'Unknown calibration clock')
    require(len(windows) == len(cal['windows_mcu_s']) and all(
        math.isclose(a,b,abs_tol=1e-8) for a,b in zip(windows,cal['windows_mcu_s'])),
        'Calibration clock conversion mismatch')


def supported(mask, start, end):
    require(0 <= start <= end <= (len(mask)-1)/100, 'Invalid local time range')
    first, last = math.floor(round(start*100,8)), math.ceil(round(end*100,8))
    require(mask.find(b'\x00',first,last+1) == -1, 'Claim crosses missing motion')


def check_geometry(cal, start, end):
    g = cal.get('geometry') or {}
    window = cal.get('action_window_s') or []
    require(cal.get('assignment') in ('brake','throttle') and g.get('mount_checked') is True and
            g.get('positive_verified') is True and type(g.get('cycles')) is int and g['cycles'] >= 3
            and isinstance(g.get('evidence'),str) and g['evidence'].strip() and len(window) == 2
            and 0 <= window[0] <= start <= end <= window[1], 'Missing action evidence')


def check_events(folder, mask, clocks, cal):
    fit, origin = clocks['alignment'], clocks['origin_mcu_s']
    previous = -1
    for kind, crossing, confirmed, candidate, direction, angle, confidence, valid, uncertainty in csv.reader(
            table(folder/'events.csv')):
        start, end = float(crossing), float(confirmed)
        require(kind in ('onset','return','release','reapply') and valid == '1'
                and math.isfinite(float(angle)) and previous < end and start < end
                and direction == ('positive' if kind in ('onset','reapply') else 'negative')
                and confidence == ('candidate' if candidate else 'motion_only'), 'Invalid motion event')
        previous = end
        supported(mask, start, end)
        if uncertainty or candidate:
            require(fit and fit['low'] <= origin+start <= origin+end <= fit['high'] and uncertainty
                    and math.isclose(float(uncertainty),fit['uncertainty_s']), 'Unsupported event timing')
        if candidate:
            check_geometry(cal,start,end)
            require(candidate == actions.label(cal['assignment'],kind), 'Incorrect action label')


def check_gaps(folder, streams):
    epochs = {(s['stream'],s['epoch']) for s in streams}
    for name, epoch, before, after, reason, lost in csv.reader(table(folder/'gaps.csv')):
        require((name,int(epoch)) in epochs and int(after)>=0 and (not before or 0<=int(before)<int(after))
                and reason in ('epoch','sequence','flagged','timing')
                and (int(lost)>0 if reason=='sequence' else not lost), 'Invalid gap record')


def validate(root):
    try:
        return _validate(Path(root))
    except (KeyError,TypeError,AttributeError,IndexError,OverflowError,csv.Error) as error:
        raise ValueError('Incomplete or malformed v1 evidence. Re-export from the originals.') from error


def _validate(root):
    require(not root.is_symlink() and not root.is_junction() and not any(p.is_symlink() or p.is_junction() for p in root.rglob('*')),
            'Keep copies of exchange files together without links')
    m = exchange.read(root)
    legs = m['legs']
    require(legs and set(legs) <= {'L', 'R'} and m['motion_hz'] == 100 and
            type(m['synthetic']) is bool and m['session_id'].strip(), 'Invalid v1 identity or motion grid')
    require(m.get('reference_kind') in (None, 'camera', 'racebox'), 'Unknown reference kind')
    required = {'intervals.csv'}
    boots = set()
    require(m['firmware_format'] == 'V18' and m['processor'], 'Missing processor or firmware provenance')
    aligned = []
    camera = []
    for side, leg in legs.items():
        folder = root / side
        require(leg['boot'] and leg['boot'].casefold() not in boots and leg['clock_id'] == side+'/'+leg['boot'],
                'Missing, repeated or inconsistent boot ID')
        boots.add(leg['boot'].casefold())
        require(m['synthetic'] or not leg['device'].startswith('synthetic-'), 'Lost synthetic label')
        required.update(side+'/'+name for name in ('anchors.jsonl','quality.json','clocks.json',
                                                   'calibration.json','gaps.csv','events.csv','motion.csv'))
        require(required <= m['sha256'].keys(), 'Missing required v1 files')
        def load(name):
            return json.loads((folder/name).read_text(encoding='utf8'))
        cal, quality, clocks = map(load, ('calibration.json','quality.json','clocks.json'))
        require(leg['calibration_id'] == m['sha256'][side+'/calibration.json'] and
                (cal['device'], cal['side']) == (leg['device'], side), 'Calibration identity mismatch')
        check_fit(folder, clocks, m.get('reference'))
        if clocks['alignment']:
            check_camera(clocks, m.get('reference_kind'))
            if clocks.get('camera_evidence'):
                check_camera_origin(camera, clocks['camera_evidence'])
                camera = clocks['camera_evidence']
        check_calibration(cal, clocks)
        qc = quality['integrity']
        require(not qc['issues'] and {s['stream'] for s in qc['streams'] if s['count']} == {'shoe','shin'},
                'Incomplete logger')
        require({'meta.json','events.jsonl','blocks.jsonl'} <= leg['sources'].keys() and
                all(re.fullmatch('[0-9a-f]{64}', h) for h in leg['sources'].values()), 'Missing source hashes')
        require(min(s['first_us'] for s in qc['streams'] if s['count'])/1e6 == clocks['origin_mcu_s'],
                'Wrong logger origin')
        for stream in qc['streams']:
            source = stream['file']
            require(re.fullmatch(r'imu_(shoe|shin)_e[0-9]+\.bin', source) and source in leg['sources'],
                    'Invalid native source')
            name = Path(source).with_suffix('.csv').name
            required.add(side+'/'+name)
            total = 0
            for line in table(folder/name, 'native'):
                require(line.count(',') == 18, 'Malformed native row')
                total += 1
            require(total == stream['count'], 'Native row count mismatch')
        counts = Counter()
        mask = bytearray()
        for i, line in enumerate(table(folder/'motion.csv')):
            t, a, r, flag, reason, confidence = line.rstrip().split(',')
            require(float(t) == i/100 and reason in exchange.REASONS, 'Invalid time grid or quality code')
            if reason == 'valid':
                require(flag == '1' and confidence == 'estimated' and math.isfinite(float(a))
                        and math.isfinite(float(r)), 'Invalid motion value')
            else:
                require((flag, confidence, a, r) == ('0', 'none', '', ''), 'Missing motion must be blank')
            mask.append(flag == '1')
            counts[reason] += 1
        require(counts == Counter(quality['counts']) and counts.total() == leg['rows'] and counts['valid'],
                'Motion and quality counts disagree')
        check_events(folder,mask,clocks,cal)
        check_gaps(folder,qc['streams'])
        if clocks['alignment']:
            aligned.append((clocks,mask,cal))
    require(required == m['sha256'].keys(), 'Unexpected or missing tables')
    for candidate, start, end in csv.reader(table(root/'intervals.csv')):
        require({cal.get('assignment') for _,_,cal in aligned} == {'brake','throttle'}
                and candidate in ('overlap_candidate','coasting_candidate') and float(start)<float(end),
                'Unsupported joint interval')
        for clocks,mask,cal in aligned:
            fit = clocks['alignment']
            a,b = from_source(float(start),fit), from_source(float(end),fit)
            require(fit['low'] <= a <= b <= fit['high'], 'Joint interval outside clock support')
            low,high = a-clocks['origin_mcu_s'],b-clocks['origin_mcu_s']
            supported(mask,low,high)
            check_geometry(cal,low,high)
    return m
