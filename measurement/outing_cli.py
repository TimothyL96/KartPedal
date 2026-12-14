"""Prepare one confirmed stint at a time. All supplied times are seconds."""
import argparse
import json
import sys
from pathlib import Path

import outing
import pipeline
from package_check import validate


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('scan', help='inspect recordings, LED IDs and optional media').add_argument('root', type=Path)
    sub.add_parser('verify', help='check a copied v1 package').add_argument('exchange', type=Path)
    run = sub.add_parser('export', help='open saved settings, recheck sources and export')
    run.add_argument('settings', type=Path)
    run.add_argument('output', type=Path)
    run.add_argument('--root', type=Path, help='relink to an intact, moved outing')
    prep = sub.add_parser('prepare', help='confirm recordings and save reviewed settings')
    prep.add_argument('root', type=Path)
    prep.add_argument('settings', type=Path)
    prep.add_argument('--session', default='')
    prep.add_argument('--left', help='relative path to confirmed left boot')
    prep.add_argument('--right', help='relative path to confirmed right boot')
    prep.add_argument('--reference', nargs=2, metavar=('KIND','ID'), help='camera or racebox, then exact ID')
    def field(flag, labels, help):
        keys = tuple(labels.split())
        prep.add_argument('--'+flag, nargs=len(keys), metavar=keys, action='append', default=[], help=help)
    field('windows', 'SIDE CLOCK STILL0 STILL1 ROCK0 ROCK1 POS0 POS1', 'logger or video seconds')
    field('reuse', 'SIDE PROFILE MOUNT STILL0 STILL1', 'same mounting only, fresh logger neutral')
    field('mount', 'SIDE ID', 'mount identifier for this fit')
    field('marker', 'SIDE ID PTS ROLE', 'manual reference seconds, fit or check')
    field('resolution', 'SIDE SECONDS SOURCE', 'observed resolution and provenance for manual times')
    field('chapter', 'SIDE FILE OFFSET', 'one per continuous original, in order from frame zero')
    field('frame', 'SIDE CHAPTER ID FRAME ROLE', 'one-based chapter, zero-based first-lit frame')
    field('detect', 'SIDE CHAPTER X Y W H IDS', 'pixel rectangle and ordered comma-separated LED IDs')
    field('action', 'SIDE ROLE CYCLES START END EVIDENCE',
          'attest secure mount and verified positive direction, brake or throttle, elapsed logger seconds')
    for command in (prep, run, sub.choices['scan']):
        command.add_argument('--cancel-file', type=Path, help='cancel when this file appears')
    return p


def make_job(a, cancel):
    selected = {s:path for s,path in [('L',a.left),('R',a.right)] if path}
    job = outing.prepare(a.root, selected, a.session, cancel)
    legs = job['legs']
    if a.reference:
        job['reference_kind'], job['reference'] = a.reference
    def fields(rows):
        for side, *values in rows:
            if side not in legs:
                raise ValueError(f'Confirm the recording for {side} first')
            yield legs[side], values
    for leg, (mount,) in fields(a.mount):
        leg['mount_id'] = mount
    for leg, (clock,*windows) in fields(a.windows):
        if 'windows' in leg or clock not in ('logger','video'):
            raise ValueError('Choose logger or video once for each leg')
        leg.update(windows=list(map(float, windows)), window_clock=clock.title()+' seconds')
    for leg, (profile,mount,start,end) in fields(a.reuse):
        if 'windows' in leg:
            raise ValueError('Choose full calibration or reuse per leg')
        leg.update(profile=profile, mount_id=mount, windows=[float(start),float(end)])
    for leg, (key,time,role) in fields(a.marker):
        markers = leg.setdefault('markers', {})
        if key in markers or role not in ('fit','check'):
            raise ValueError('Use distinct logged IDs and fit/check roles')
        markers[key] = dict(pts=float(time), role=role)
    for leg, (resolution,source) in fields(a.resolution):
        leg.update(marker_resolution_s=float(resolution), marker_source=source)
    for leg, (file,offset) in fields(a.chapter):
        if 'markers' in leg:
            raise ValueError('Select camera frames or manual reference times per leg')
        leg.setdefault('chapters',[]).append(dict(file=file, offset_s=float(offset), frames={}))
    for leg, (index,key,frame,role) in fields(a.frame):
        if int(index)<1 or role not in ('fit','check'):
            raise ValueError('Use chapter 1 or later and fit/check roles')
        frames = leg['chapters'][int(index)-1]['frames']
        if key in frames:
            raise ValueError('Repeated frame ID')
        frames[key] = dict(frame=int(frame), role=role)
    for leg, (index,x,y,w,h,ids) in fields(a.detect):
        chapter = leg['chapters'][int(index)-1]
        if int(index)<1 or chapter.pop('frames'):
            raise ValueError('Choose detection or manual frames per chapter')
        chapter.update(led_roi=list(map(int,[x,y,w,h])), marker_ids=ids.split(','))
    for leg, (role,count,start,end,evidence) in fields(a.action):
        if int(count)<3 or not evidence.strip() or role not in ('brake','throttle'):
            raise ValueError('Confirm at least three cycles, role and evidence or omit --action')
        leg.update(assignment=role, action_window_s=[float(start),float(end)],
                   geometry=dict(cycles=int(count), evidence=evidence, positive_verified=True, mount_checked=True))
    outing.validate_job(job, a.root, cancel=cancel)
    pipeline.check_cancel(cancel)
    outing.save_job(job, a.root, a.settings, cancel=cancel)
    return dict(settings=str(a.settings), session_id=job['session_id'], sides=list(legs), synthetic=job['synthetic'])


class CancelFile:
    def __init__(self, path):
        self.path = path

    def is_set(self):
        return self.path is not None and self.path.exists()


def main(argv=None):
    p = parser()
    a = p.parse_args(argv)
    try:
        cancel = CancelFile(getattr(a, 'cancel_file', None))
        pipeline.check_cancel(cancel)
        if a.command == 'scan':
            data = outing.discover(a.root, cancel)
        elif a.command == 'prepare':
            data = make_job(a, cancel)
        elif a.command == 'verify':
            data = validate(a.exchange)
        else:
            job, root = outing.load_job(a.settings, a.root, cancel=cancel)
            report = outing.export(job, root, a.output, lambda msg: print(msg,file=sys.stderr,flush=True), cancel)
            package = a.output/'exchange'
            data = dict(exchange=str(package), warnings=report['warnings'], legs={})
            for side, leg in report['legs'].items():
                clock = json.loads((package/side/'clocks.json').read_text(encoding='utf8'))
                data['legs'][side] = dict(coverage=leg['quality_counts'], alignment=clock['alignment'])
        print(json.dumps(data, indent=2, allow_nan=False))
    except (InterruptedError, KeyboardInterrupt):
        p.exit(130, 'Processing cancelled. Retry with a fresh destination.\n')
    except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
        p.error(f'{exc}. Check the selected files and evidence.')


if __name__ == '__main__':
    main()
