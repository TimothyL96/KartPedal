"""Per-boot marker review. Keep measurements on the logger grid even with a camera fit."""
import csv
import math

from engine import clock_fit, from_source, to_source
from markers import detect, logged_edges
from video import index_clip


def checked_alignment(edges, settings, sensors, reference):
    markers = settings.get('markers', {})
    resolution = settings.get('marker_resolution_s')
    if not isinstance(reference, str) or not reference.strip():
        raise ValueError("Set the shared reference ID to align this boot")
    if not isinstance(resolution, (float, int)) or not 0 < resolution <= .05:
        raise ValueError("Supply the first-lit observation resolution in seconds, up to 0.050")
    if not isinstance(settings.get('marker_source'),str) or not settings['marker_source'].strip():
        raise ValueError("Describe where the marker observations came from")
    times = dict(edges)
    if len(times) != len(edges):
        raise ValueError("Repeated logged marker ID. Inspect the original boot")
    if set(markers) - times.keys():
        raise ValueError("A selected marker ID is missing from this boot")
    pairs = sorted((times[k], float(v['pts']), v['role']) for k, v in markers.items())
    if any(x >= a or y >= b for (x,y,_), (a,b,_) in zip(pairs, pairs[1:])):
        raise ValueError("Duplicate or reversed first-lit times. Check IDs and chapter order")
    fit = clock_fit(pairs)
    if not fit['withheld']:
        raise ValueError("Reserve an interior marker as an independent check")
    if not sensors or any(c['check_residual_us'] is None or abs(c['check_residual_us']) > 3000
                          or c['max_residual_us'] > 3000
                          for c in sensors.values()):
        raise ValueError("Missing or unreliable independent sensor check. Inspect FIFO anchors per epoch")
    uncertainty = resolution + fit['residual_ms']/1000 + max(
        c['uncertainty_us'] for c in sensors.values())/1e6 + .005
    if uncertainty > .05:
        raise ValueError(f"Estimated uncertainty {1000*uncertainty:.1f} ms exceeds 50 ms. Review first-lit frames")
    return dict(fit, reference=reference, resolution_s=resolution,
                offset_s=to_source(0, fit), drift_ppm=(fit['slope']-1)*1e6,
                residuals_s={k:to_source(times[k],fit)-float(v['pts']) for k,v in markers.items()},
                uncertainty_s=uncertainty)


def observations(index, selected, chapter, offset):
    """Stream the index. The preceding unlit frame bounds each edge observation."""
    wanted = {}
    for key, value in selected.items():
        item = value if isinstance(value, dict) else dict(frame=value)
        frame = item.get('frame')
        if type(frame) is not int or frame <= 0 or frame in wanted:
            raise ValueError("Use distinct first-lit frame numbers after a visible dark frame")
        wanted[frame] = (str(key), item.get('role'))
    previous = None
    with index.open() as rows:
        for row in csv.DictReader(rows):
            frame, t = int(row['frame']), float(row['elapsed_s'])
            if frame in wanted:
                key, role = wanted.pop(frame)
                yield key, dict(frame=frame, role=role, chapter=chapter, source_pts_s=float(row['source_pts_s']),
                                elapsed_s=t, pts=offset+t, resolution_s=round(t-previous, 9))
            previous = t
    if wanted:
        raise ValueError("Selected frame lies outside the original chapter")


def camera_markers(chapters, base, out, cache, sources, digest, notify, cancel=None):
    markers, evidence = {}, []
    end = None
    used = set()
    for i, chapter in enumerate(chapters):
        clip = (base/chapter['file']).resolve()
        offset = float(chapter.get('offset_s', 0 if len(chapters)==1 else math.nan))
        if not math.isfinite(offset) or (end is not None and abs(offset-end) > .001):
            raise ValueError("Use verified continuous chapter offsets. Treat stops or edits as separate spans")
        if clip not in cache:
            notify(f"Reading original frame times for chapter {i+1}")
            index = out/f'camera-{len(cache)}-frames.csv'
            sources[str(clip)] = digest(clip)
            cache[clip] = (index, index_clip(clip, index, cancel=cancel))
        index, info = cache[clip]
        if sources[str(clip)] in used:
            raise ValueError("Repeated camera chapter. Check recording order")
        used.add(sources[str(clip)])
        if info['max_frame_interval_s'] > max(.05, 3*info['frame_period_s']):
            raise ValueError("Camera timestamp gap. Use continuous source spans or process locally")
        end = offset + info['duration']
        evidence.append(dict(info, offset_s=offset, file=clip.name, sha256=sources[str(clip)]))
        if 'frames' in chapter:
            frames = chapter['frames']
            method = 'manual'
        else:
            notify(f"Detecting complete LED pulses in chapter {i+1}")
            detected = detect(clip, index, chapter['led_roi'], chapter['marker_ids'], minimum=0, cancel=cancel)
            frames = {k: v['frame'] for k,v in detected.items()}
            method = 'LED'
        for key, value in observations(index, frames, i, offset):
            if key in markers:
                raise ValueError("A marker ID occurs more than once in these chapters")
            markers[key] = dict(value, method=method)
    if len(markers) < 3:
        raise ValueError("Select two outer rises and an independent interior rise")
    for i, m in enumerate(markers.values()):
        if m['role'] is None:
            m['role'] = 'fit' if i in (0,len(markers)-1) else 'check'
    return dict(markers=markers, camera_evidence=evidence, marker_source='first-lit original frames',
                marker_resolution_s=max(m['resolution_s'] for m in markers.values()))


def check_camera_origin(previous, current):
    # One camera reference must describe one picture at each instant.
    for a in previous:
        for b in current:
            ta, tb = a['offset_s'], b['offset_s']
            if a['sha256'] == b['sha256']:
                if abs(ta-tb) > 1e-6:
                    raise ValueError("Same chapter with different offsets. Confirm a single frame-zero origin")
            elif min(ta+a['duration'], tb+b['duration']) - max(ta,tb) > .001:
                raise ValueError("Different chapters overlap between legs. Check which camera and stint each uses")


def prepare(settings, job, stage, sensor_fits, base, out, cache, sources, digest, notify, cancel=None):
    """Fail closed for optional sync. A video-derived calibration cannot fall back to MCU seconds."""
    clock = settings.get('window_clock', 'Logger seconds')
    if clock not in ('Logger seconds', 'Video seconds'):
        raise ValueError("Choose Logger seconds or Video seconds")
    reviewed = dict(settings)
    # Output-only fields must never be trusted on readback.
    reviewed.pop('camera_evidence', None)
    issue = fit = None
    chapters = settings.get('chapters')
    try:
        if chapters or settings.get('auto_led'):
            # Never substitute previously saved manual markers after a failed camera read.
            reviewed['markers'] = {}
        edges = logged_edges(stage, require_complete=True)
        if chapters or settings.get('auto_led'):
            if not chapters:
                chapters = [dict(file=job.get('video'), led_roi=settings['led_roi'],
                                 marker_ids=settings.get('marker_ids') or [k for k,_ in edges])]
            reviewed.update(camera_markers(chapters, base, out, cache, sources, digest, notify, cancel))
        sensors = {k:f.report() for k,f in sensor_fits.items()}
        fit = checked_alignment(edges, reviewed, sensors, job.get('reference'))
    except (ValueError, KeyError, TypeError, FileNotFoundError) as exc:
        issue = f"{exc}. Review markers or use logger seconds for local motion."
    windows = settings['windows']
    reviewed['window_evidence'] = dict(clock=clock, observed_s=windows)
    if clock == 'Video seconds':
        if job.get('reference_kind') == 'racebox':
            raise ValueError("Video calibration needs a camera reference, not RaceBox elapsed seconds")
        if not fit:
            raise ValueError(f"Cannot convert video calibration. {issue}")
        converted = [from_source(t,fit) for t in windows]
        if any(not fit['low'] <= t <= fit['high'] for t in converted):
            raise ValueError("Calibration falls outside checked camera anchors. Use logger seconds or wider anchors")
        reviewed['windows'] = converted
        reviewed['window_evidence']['reference'] = fit['reference']
    return reviewed, fit, issue
