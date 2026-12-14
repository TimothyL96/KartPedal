"""Private outing discovery and exchange preparation shared by the desktop and CLI."""
import csv
import json
import math
import os
import shutil
import tempfile
from collections import Counter
from pathlib import Path

import pipeline
from markers import logged_edges


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _linked(path):
    return path.is_symlink() or path.is_junction()


def _inside(root, name):
    path = root / name
    _check(path.resolve().is_relative_to(root), f'Choose a recording inside the outing folder: {name}')
    _check(not _linked(path), f'Copy the original instead of linking {name}')
    return path.resolve(strict=True)


def _inspect(root, folder, verify=True, cancel=None):
    name = folder.relative_to(root).as_posix()
    item = dict(path=name, side='', device='', boot='', issues=[], markers=[], synthetic=False,
                suggestion='Inspect this recording before selecting it')
    try:
        _check(not any(_linked(p) for p in folder.iterdir()), 'Replace links with complete originals')
        for f in ('meta.json','blocks.jsonl','events.jsonl'):
            _check((folder/f).is_file(), 'Missing '+f+' — copy the complete boot')
        meta = json.loads((folder/'meta.json').read_text(encoding='utf8'))
        item.update(side=meta['side'], device=meta['device_id'], boot=meta['boot_uuid'])
        _check(item['side'] in ('L','R') and all(isinstance(item[k], str) and item[k].strip()
               for k in ('boot','device')), 'Invalid side, device or boot identity')
        item['synthetic'] = item['device'].startswith('synthetic-')
        for sensor in ('shoe','shin'):
            _check(any(folder.glob('imu_'+sensor+'_e*.bin')), 'Missing '+sensor+' recording')
        if verify:
            with tempfile.TemporaryDirectory() as tmp:
                qc = pipeline.verify_raw(folder, Path(tmp)/'decoded', cancel)
                item['issues'].extend(qc['issues'])
                item['streams'] = qc['streams']
                if not qc['issues']:
                    item['markers'] = logged_edges(Path(tmp)/'decoded')
        if not item['issues']:
            item['suggestion'] = f"{item['side']} from logger metadata. Confirm stint and mounting."
    except InterruptedError:
        raise
    except (OSError, KeyError, TypeError, ValueError) as exc:
        item['issues'].append(f'{name}: {exc}')
    return item


def discover(root, cancel=None):
    root = Path(root).resolve(strict=True)
    _check(root.is_dir(), 'Choose the outing folder')
    result = dict(boots=[], videos=[], gps=[], issues=[])
    issues = result['issues']
    for base, dirs, names in os.walk(root, onerror=lambda e: issues.append(str(e))):
        pipeline.check_cancel(cancel)
        folder = Path(base)
        dirs[:] = sorted(d for d in dirs if d != '.git' and not _linked(folder/d))
        if any(n in names for n in ('meta.json','blocks.jsonl','events.jsonl')) or any(
                n.startswith('imu_') and n.endswith('.bin') for n in names):
            result['boots'].append(_inspect(root, folder, cancel=cancel))
        for name in sorted(names):
            p = folder/name
            rel = p.relative_to(root).as_posix()
            if _linked(p):
                continue
            if p.suffix.lower() in ('.mp4','.mov','.m4v','.mkv'):
                result['videos'].append(rel)
            if p.suffix.lower() == '.csv':
                try:
                    with p.open('rb') as f:
                        lines = f.read(65536).decode('utf-8-sig', errors='replace').splitlines()
                    if any({'Record','Time','Latitude','Longitude','Speed','Lap'} <= set(row)
                           for row in csv.reader(lines)):
                        result['gps'].append(rel)
                    elif any('racebox' in line.lower() for line in lines[:4]):
                        issues.append(f'{rel}: check RaceBox fields and units')
                except (OSError, csv.Error) as exc:
                    issues.append(f'{rel}: {exc}')
    boots = result['boots']
    ids = Counter(b['boot'].casefold() for b in boots if isinstance(b['boot'], str) and b['boot'])
    for b in boots:
        if isinstance(b['boot'], str) and ids[b['boot'].casefold()] > 1:
            b['issues'].append('Duplicate boot. Isolate one verified copy before selecting it.')
            b['suggestion'] = 'Compare the originals and keep one copy in this outing.'
    for side in ('L','R'):
        if sum(b['side']==side and not b['issues'] for b in boots) > 1:
            issues.append(f'Multiple {side} boots. Match the stint and refit notes before pairing.')
    if not boots:
        issues.append('No recording found. Copy the whole boot including meta.json and both IMUs.')
    issues.extend(issue for b in boots if b['side'] not in ('L','R') for issue in b['issues'])
    result['decisions'] = dict(
        recordings='Confirm one intact boot for each available side in one stint.',
        calibration='Each leg needs neutral, common rocking and positive intervals in logger or verified video seconds.',
        clock='Local motion is available without alignment. To align, give reference kind, ID, outer rises, an interior check and resolution.')
    return result


def _files(job, root):
    for side, leg in job['legs'].items():
        folder = _inside(root, leg['directory'])
        for p in sorted(folder.iterdir()):
            if p.is_file() and p.suffix.lower() in ('.bin','.json','.jsonl'):
                _check(not _linked(p), 'Linked source file '+p.name)
                yield side+'/'+p.name, p
        if leg.get('profile'):
            yield side+'/profile', (root/leg['profile']).resolve(strict=True)
        for i, chapter in enumerate(leg.get('chapters') or []):
            yield f'{side}/chapter/{i}', _inside(root, chapter['file'])
    if job.get('video'):
        yield 'video', _inside(root, job['video'])
    if (job.get('gps') or {}).get('file'):
        yield 'gps', _inside(root, job['gps']['file'])


def _fingerprint(job, root, *, extend=False, cancel=None):
    hashes, cache = {}, {}
    for key, p in _files(job, root):
        if p not in cache:
            cache[p] = pipeline.digest(p, cancel)
        hashes[key] = cache[p]
    expected = job.get('fingerprints', {})
    for key in sorted(expected.keys() | hashes.keys()):
        if extend and (key.endswith('/profile') or '/chapter/' in key or key in ('video','gps')) and (
                key not in hashes or key not in expected):
            continue
        if expected and expected.get(key) != hashes.get(key):
            raise ValueError(f'{key} changed or missing. Restore the original or confirm a new recording and recalibrate.')
    return hashes


def prepare(root, selections, session_id='', cancel=None):
    root = Path(root).resolve(strict=True)
    _check(selections and set(selections) <= {'L','R'}, 'Confirm one recording per available side')
    job = dict(session_id=session_id.strip() or root.name, legs={}, synthetic=False)
    ids = set()
    for side, name in selections.items():
        item = _inspect(root, _inside(root, name), cancel=cancel)
        _check(not item['issues'], '; '.join(item['issues']))
        _check(side == item['side'], f"{name} is recorded as {item['side']}. Check your assignment.")
        _check(item['boot'].casefold() not in ids, 'Repeated boot. Keep each recording separate.')
        ids.add(item['boot'].casefold())
        job['legs'][side] = dict(directory=item['path'], window_clock='Logger seconds')
        job['synthetic'] |= item['synthetic']
    job['fingerprints'] = _fingerprint(job, root, cancel=cancel)
    return job


def _numbers(values, n):
    return isinstance(values, (list, tuple)) and len(values)==n and all(
        type(v) in (int,float) and math.isfinite(v) for v in values)


def validate_job(job, root, destination=None, *, cancel=None):
    root = Path(root).resolve(strict=True)
    _check(job.get('legs') and set(job['legs']) <= {'L','R'}, 'Choose one or both legs')
    _check(job.get('grid_hz',100) == 100 and type(job.get('synthetic',False)) is bool,
           'Use a 100 Hz motion grid and a boolean synthetic flag')
    _check(job.get('reference_kind') in (None,'camera','racebox'), 'Select camera or racebox')
    for key in ('reference','session_id'):
        if job.get(key) is not None:
            _check(isinstance(job[key],str) and job[key].strip()==job[key] and job[key], f'Check {key}')
    if job.get('reference_kind'):
        _check(job.get('reference'), 'Enter the exact reference ID')
    if job.get('gps') and job['gps'].get('file'):
        _check(job['gps'].get('unit') in ('km/h','m/s','mph'), 'Confirm GPS speed units')
    ids, folders = set(), []
    for side, leg in job['legs'].items():
        folder = _inside(root, leg['directory'])
        folders.append(folder)
        b = _inspect(root, folder, verify=False)
        _check(not b['issues'], '; '.join(b['issues']))
        _check(side == b['side'] and b['boot'].casefold() not in ids, 'Side mismatch or repeated boot')
        ids.add(b['boot'].casefold())
        _check(leg.get('window_clock','Logger seconds') in ('Logger seconds','Video seconds'),
               'Use Logger seconds or Video seconds')
        w = leg.get('windows')
        _check((_numbers(w,6) or (leg.get('profile') and _numbers(w,2))) and 0<=w[0]<w[1]
               and (len(w)==2 or w[1]<=w[2]<=w[4]<w[5]<=w[3]), f'{side}: check calibration windows in seconds')
        _check(leg.get('assignment') in (None,'','brake','throttle'), 'Unknown role')
        thresholds = leg.get('event_thresholds',[3,1.5,.04])
        _check(_numbers(thresholds,3) and 0<thresholds[1]<thresholds[0]<90 and .01<=thresholds[2]<=1,
               'Check onset, return (degrees) and dwell (seconds)')
        if leg.get('marker_resolution_s') is not None:
            resolution = leg['marker_resolution_s']
            _check(_numbers([resolution], 1) and 0 < resolution <= 1,
                   'Use the observed marker resolution in seconds')
        for marker in leg.get('markers', {}).values():
            _check(marker.get('role') in ('fit','check') and _numbers([marker.get('pts')], 1),
                   'Use finite reference seconds and a fit or check role')
        if leg.get('chapters') or leg.get('window_clock') == 'Video seconds' or leg.get('auto_led'):
            _check(job.get('reference_kind') != 'racebox', 'Video observations require a camera reference')
        for chapter in leg.get('chapters', []):
            _check(_numbers([chapter.get('offset_s',0)],1), 'Enter camera offsets in seconds')
            if 'led_roi' in chapter:
                _check(_numbers(chapter['led_roi'],4) and all(type(x) is int for x in chapter['led_roi'])
                       and min(chapter['led_roi'])>=0 and min(chapter['led_roi'][2:])>=2,
                       'Enter a valid LED rectangle in pixels')
        if leg.get('action_window_s'):
            span = leg['action_window_s']
            _check(_numbers(span,2) and 0<=span[0]<span[1], 'Check action limits in elapsed logger seconds')
    if destination is not None:
        dest = pipeline.project_output(destination)
        _check(not dest.exists() and not any(dest.is_relative_to(p) for p in folders),
               'Choose a fresh destination outside all boot folders')
        parent = next(p for p in dest.parents if p.exists())
        _check(parent.is_dir(), 'Choose a writable output folder')
        size = sum(p.stat().st_size for d in folders for p in d.glob('imu_*.bin'))
        _check(shutil.disk_usage(parent).free >= 12*size + 8*1024**2,
               'Insufficient disk space for staging and exchange. Free space and retry.')
        with tempfile.TemporaryFile(dir=parent):
            pass
    return _fingerprint(job, root, extend=True, cancel=cancel)


def save_job(job, root, path, *, cancel=None):
    root, path = Path(root).resolve(), Path(path).resolve()
    pipeline.protect_recordings(path)
    _check(not any(path.is_relative_to(_inside(root, l['directory'])) for l in job['legs'].values()),
           'Save settings outside the boot')
    _check(path.suffix.lower()=='.json' and not path.exists(), 'Choose a new .json settings file')
    try:
        location = os.path.relpath(root, path.parent)
    except ValueError:
        location = str(root)
    snapshot = dict(job, fingerprints=_fingerprint(job, root, extend=True, cancel=cancel), outing_root=location, outing_version=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(snapshot, allow_nan=False, indent=2)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        tmp = Path(file.name)
    try:
        tmp.write_text(data, encoding='utf8')
        pipeline.check_cancel(cancel)
        # Windows rename is exclusive. Hard-link publication is exclusive on POSIX.
        if os.name == 'nt':
            tmp.rename(path)
        else:
            os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def load_job(path, root=None, *, cancel=None):
    path = Path(path).resolve()
    job = json.loads(path.read_text(encoding='utf-8-sig'))
    _check(isinstance(job, dict) and isinstance(job.get('legs'), dict) and job['legs']
           and set(job['legs']) <= {'L','R'} and all(
               isinstance(leg,dict) and isinstance(leg.get('directory'),str) and leg['directory']
               for leg in job['legs'].values()),
           'Open a saved outing or settings.json with at least one recording')
    version = job.pop('outing_version', None)
    _check(version in (None,1), 'Unsupported outing version')
    if version:
        _check(isinstance(job.get('fingerprints'), dict) and job['fingerprints'],
               'Saved source hashes missing. Confirm the original recordings again.')
    saved = path.parent/job.pop('outing_root','.')
    _check(root is None or job.get('fingerprints'), 'Legacy settings need original files before relinking')
    legacy = not job.get('fingerprints')
    if legacy and any(Path(v['directory']).is_absolute() for v in job['legs'].values()):
        saved = Path(os.path.commonpath([str(p.resolve()) for p in
                      [saved/l['directory'] for l in job['legs'].values()]+
                      [saved/p for p in (job.get('video'), (job.get('gps') or {}).get('file')) if p]]))
        for leg in job['legs'].values():
            for field in ('directory','profile'):
                if leg.get(field):
                    leg[field] = str((path.parent/leg[field]).resolve())
        if job.get('video'):
            job['video'] = str((path.parent/job['video']).resolve())
        if (job.get('gps') or {}).get('file'):
            job['gps']['file'] = str((path.parent/job['gps']['file']).resolve())
    root = Path(root or saved).resolve(strict=True)
    for leg in job['legs'].values():
        leg['directory'] = _inside(root, leg['directory']).relative_to(root).as_posix()
        for chapter in leg.get('chapters',[]):
            chapter['file'] = _inside(root, chapter['file']).relative_to(root).as_posix()
    if job.get('video'):
        job['video'] = _inside(root, job['video']).relative_to(root).as_posix()
    if (job.get('gps') or {}).get('file'):
        job['gps']['file'] = _inside(root, job['gps']['file']).relative_to(root).as_posix()
    job['fingerprints'] = _fingerprint(job, root, cancel=cancel)
    if legacy:
        job['synthetic'] = bool(job.get('synthetic')) or any(
            _inspect(root, root/v['directory'], verify=False)['synthetic'] for v in job['legs'].values())
    return job, root


def export(job, root, destination, notify=print, cancel=None):
    root = Path(root).resolve()
    pipeline.check_cancel(cancel)
    notify('Checking recording fingerprints and free space')
    checked = dict(job, fingerprints=validate_job(job, root, destination, cancel=cancel))
    def final_check(out):
        notify('Checking originals before publication')
        _fingerprint(checked, root, cancel=cancel)
        _check(not Path(destination).exists(), 'Destination already exists')
        pipeline.save(out/'settings.json', dict(checked, outing_root=str(root), outing_version=1))
    return pipeline.run(checked, root, destination, notify, standalone=True,
                        prepublish=final_check, cancel=cancel)
