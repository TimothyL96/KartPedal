"""Portable v1 tables. Times on disk stay in the originating logger domain."""
import csv
import actions
import hashlib
import json
from pathlib import Path

import numpy as np
from engine import AXES, clock_fit, to_source
from markers import logged_edges

VERSION = 'kartpedal/1'
UNITS = dict(time='s', angle='deg', rate='deg/s', acceleration='g', gyro='deg/s')
REASONS = ('valid', 'missing_or_uncertain', 'reacquiring', 'off_axis')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def put(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding='utf8')


def read(root):
    root = Path(root)
    m = json.loads((root/'manifest.json').read_text(encoding='utf8'))
    if m['schema'] != VERSION or m['units'] != UNITS:
        raise ValueError('Unsupported KartPedal schema or units')
    for p in root.rglob('*'):
        if p.is_file() and p.name != 'manifest.json':
            if sha(p) != m['sha256'].get(p.relative_to(root).as_posix()):
                raise ValueError('Table checksum mismatch')
    if len(m['sha256']) != sum(p.is_file() for p in root.rglob('*'))-1:
        raise ValueError('Missing tables')
    return m


def native(folder, dest, meta, calibration, origin, gaps, fits):
    previous = {}
    for path in sorted(folder.glob('imu_*_e*.bin')):
        _, name, number = path.stem.split('_')
        epoch = int(number[1:])
        fit = fits.get((name, epoch))
        cfg, profile = meta['config'][name], calibration[name]
        frame = np.asarray(profile['frame'])
        with path.open('rb') as src, (dest/(path.stem+'.csv')).open('w', newline='') as out:
            out.write('epoch,seq,tick24,mcu_us,elapsed_s,flags,clock_valid,ax,ay,az,gx,gy,gz,x_g,y_g,z_g,x_dps,y_dps,z_dps\n')
            src.seek(48)
            while len(rows := np.fromfile(src, AXES, 4096)):
                t, ok = fit.seconds(rows) if fit else (rows['us']/1e6, np.zeros(len(rows), bool))
                a = rows['axes'].astype(float)
                a[:, :3] = a[:, :3] @ frame.T * (cfg['accel_range_g']/32768)
                a[:, 3:] = (a[:, 3:] * (cfg['gyro_range_dps']/32768)
                            - np.rad2deg(profile['bias'])) @ frame.T
                for seq, tick, us, flags, counts, seconds, good, axes in zip(
                        *[rows[k].tolist() for k in ('seq','tick','us','flags','axes')],
                        (t-origin).tolist(), ok.tolist(), a.tolist()):
                    prior = previous.get(name)
                    if prior and epoch != prior[0]:
                        gaps.writerow([name, epoch, prior[2], us, 'epoch', None])
                    elif seq != (expected := prior[1]+1 if prior else 0):
                        gaps.writerow([name, epoch, prior[2] if prior else None, us, 'sequence', seq-expected])
                    previous[name] = epoch, seq, us
                    out.write(('%d,%d,%d,%d,%.9f,%d,%d,' + '%d,'*6 + '%.9g,'*5 + '%.9g\n') %
                              (epoch, seq, tick, us, seconds, flags, good, *counts, *axes))


def alignment(edges, settings, sensors, reference):
    markers = settings.get('markers', {})
    try:
        resolution = float(settings.get('marker_resolution_s', 0))
        if not reference or not 0 < resolution <= .05 or len(edges) != len(dict(edges)):
            return None
        times = dict(edges)
        pairs = [(times[k], float(v['pts']), v['role']) for k,v in markers.items()]
        fit = clock_fit(pairs)
        if not fit['withheld'] or len(set(x for x,_,_ in pairs)) != len(pairs):
            return None
        if not sensors or any(c['check_residual_us'] is None for c in sensors.values()):
            return None
        uncertainty = resolution + fit['residual_ms']/1000 + max(
            c['uncertainty_us'] for c in sensors.values())/1e6 + .005
        if uncertainty > .05:
            return None
        return dict(fit, reference=reference, resolution_s=resolution,
                    offset_s=to_source(0, fit), drift_ppm=(fit['slope']-1)*1e6,
                    residuals_s={k:to_source(times[k],fit)-float(v['pts']) for k,v in markers.items()},
                    uncertainty_s=uncertainty)
    except (KeyError, ValueError, TypeError):
        return None


def leg(root, side, folder, reference, settings, result, binary, fits):
    dest = root/side
    dest.mkdir(parents=True)
    meta = json.loads((folder/'meta.json').read_text())
    origin = result['clock']['x0']
    put(dest/'quality.json', dict(integrity=result['integrity'], counts=result['quality_counts']))
    put(dest/'calibration.json', dict(version=1, orientation_reused=bool(settings.get('profile')),
        neutral_deg={k:p.get('neutral_deg',0.) for k,p in result['calibration'].items()}, device=result['device'], side=side,
        config=meta['config'], windows_mcu_s=settings['windows'], sensors=result['calibration'],
        assignment=settings.get('assignment'), geometry=settings.get('geometry'),
        action_window_s=settings.get('action_window_s'), thresholds=settings.get('event_thresholds', [3,1.5,.04])))
    with (dest/'gaps.csv').open('w', newline='') as f:
        gaps = csv.writer(f)
        gaps.writerow(['sensor','epoch','before_us','after_us','reason','lost'])
        native(folder, dest, meta, result['calibration'], origin, gaps, fits)
    with (folder/'events.jsonl').open() as src, (dest/'anchors.jsonl').open('w') as out:
        for line in src:
            if json.loads(line)['type'] in ('anchor','marker'):
                out.write(line)
    fit = alignment(logged_edges(folder), settings, result['sensor_clocks'], reference)
    put(dest/'clocks.json', dict(origin_mcu_s=origin, sensors=result['sensor_clocks'],
        markers=settings.get('markers', {}), source=settings.get('marker_source','observed LED rises'),
        marker_resolution_s=settings.get('marker_resolution_s'), alignment=fit))
    with binary.open('rb') as src, (dest/'motion.csv').open('w', newline='') as out:
        out.write('elapsed_s,angle_deg,rate_deg_s,valid,reason,confidence\n')
        i = 0
        while len(block := np.fromfile(src, '<f4', 30000)):
            for angle, rate, reason in block.reshape(-1,3).tolist():
                values = f'{angle:.9g},{rate:.9g},1,valid,estimated' if not reason else f',,0,{REASONS[int(reason)]},none'
                out.write(f'{i/100:.2f},{values}\n')
                i += 1
    def samples():
        with binary.open('rb') as src:
            index = 0
            while len(block := np.fromfile(src, '<f4', 30000)):
                for angle in block[::3].tolist():
                    yield index/100, angle
                    index += 1
    states = actions.detect(dest, settings, fit, origin, samples())
    return dict(device=result['device'], boot=result['boot'], clock_id=side+'/'+result['boot'],
                firmware_sha256=meta.get('firmware_sha256'), calibration_id=sha(dest/'calibration.json'),
                rows=i), states


def publish(root, job, legs, states):
    with (root/'intervals.csv').open('w', newline='') as out:
        w = csv.writer(out)
        w.writerow(['candidate','reference_start_s','reference_end_s'])
        if len(states)==2:
            w.writerows(actions.joint(states['L'], states['R']))
    hashes = {p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()}
    put(root/'manifest.json', dict(schema=VERSION, processor='v18.exchange.1', firmware_format='V18',
        session_id=job.get('session_id') or '+'.join(v['boot'] for v in legs.values()),
        reference=job.get('reference'), synthetic=bool(job.get('synthetic')) or
        any(v['device'].startswith('synthetic-') for v in legs.values()),
        units=UNITS, motion_hz=100, legs=legs, sha256=hashes))
