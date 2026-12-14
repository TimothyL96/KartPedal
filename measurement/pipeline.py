"""Offline application entry point. Publish a complete run atomically, keep raw inputs untouched."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from synchronization import prepare, check_camera_origin
import math
from engine import process,clock_fit,from_source,timing
from racebox import records
from video import index_clip
from markers import detect,logged_edges

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
def digest(path, cancel=None):
    # Large camera originals can take minutes to hash on removable storage.
    result = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(4 * 1024 * 1024):
            check_cancel(cancel)
            result.update(block)
    return result.hexdigest()


def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        json.dump(value,f,indent=2,allow_nan=False);tmp=f.name
    os.replace(tmp,path)
def protect_recordings(path):
    for parent in Path(path).resolve().parents:
        if (parent/'meta.json').is_file() and (
                (parent/'blocks.jsonl').is_file() or (parent/'events.jsonl').is_file()):
            raise ValueError("Keep output outside original SD recordings")


def project_output(path):
    p=Path(path).resolve()
    if PROJECT not in p.parents:raise ValueError("Choose an output location inside KartPedal")
    protect_recordings(p)
    return p
def check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise InterruptedError("Processing cancelled")


def verify_raw(source,stage,cancel=None):
    check_cancel(cancel)
    with subprocess.Popen(['node',str(HERE/'verify-stream.mjs'),str(source),str(stage)],
                          stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
                          text=True,encoding='utf-8',errors='replace') as proc:
        try:
            while True:
                try:
                    _, error = proc.communicate(timeout=.2)
                    break
                except subprocess.TimeoutExpired:
                    check_cancel(cancel)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
    if proc.returncode not in (0,2) or not (stage/'qc.json').exists():
        raise ValueError("Decoder could not open this session: "+error[-650:])
    return json.loads((stage/'qc.json').read_text())


def run(job,base,destination,notify=print, *, standalone=False,prepublish=None,cancel=None):
    check_cancel(cancel)
    packages={};states={};cache={};camera_evidence=[]
    if standalone:
        import exchange
        job=dict(job,gps=None,device_only=False)
        if job.get('reference_kind') not in (None,'camera','racebox'):
            raise ValueError("Select camera or racebox as the reference clock")
        if any(v.get('chapters') or v.get('auto_led') or v.get('window_clock')=='Video seconds'
               for v in job.get('legs',{}).values()):
            if job.get('reference_kind')=='racebox':
                raise ValueError("First-lit camera frames need a camera reference")
            job['reference_kind']='camera'
    base=Path(base);dest=project_output(destination)
    if dest.exists():raise ValueError("Output already exists. Choose a new run name.")
    if not job.get('legs') or set(job['legs'])-{'L','R'}:raise ValueError("Import one or two SD recording folders")
    raw={s:(base/v['directory']).resolve() for s,v in job['legs'].items()}
    if any(p==dest or p in dest.parents for p in raw.values()):raise ValueError("Keep output outside original SD recordings")
    dest.parent.mkdir(parents=True,exist_ok=True)
    wall=time.perf_counter();sources={};quality={};stages={};n=0
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='.kartpedal-') as temp:
        out=Path(temp)/'run';out.mkdir()
        video=None;duration=job.get('duration')
        if not standalone and job.get('video'):
            notify('Indexing original video presentation times');p=(base/job['video']).resolve()
            video=index_clip(p,out/'source-frames.csv');duration=video['duration'];sources[str(p)]=digest(p, cancel)
        device_only=bool(job.get('device_only'))
        if device_only and (video or len(raw)!=1 or (job.get('gps') or {}).get('anchors')):
            raise ValueError("Logger-only export uses a single foot. Remove the video and GPS anchor pairs or select camera alignment.")
        if not standalone and not device_only and (duration is None or not math.isfinite(duration) or not 0<duration<=86400):raise ValueError("Select a video or enter a session duration up to 24 hours")
        motion={};warnings=[]
        for s,settings in sorted(job['legs'].items()):
            src=raw[s];meta=json.loads((src/'meta.json').read_text(encoding='utf8'))
            if meta['side']!=s:raise ValueError(f"Selected {s} but SD metadata says {meta['side']}")
            notify(f'{s} • Verifying SD header, journal, raw records and CRC')
            tick=time.perf_counter();stage=Path(temp)/('verified-'+s)
            qc=verify_raw(src,stage,cancel);stages[s+'_decode_s']=time.perf_counter()-tick
            if qc['issues']:raise ValueError(f"{s} integrity check failed: "+'; '.join(qc['issues'])+". Keep the card original and inspect the journal.")
            for p in src.iterdir():
                if p.is_file() and p.suffix in ('.bin','.json','.jsonl'):sources[str(p)]=digest(p, cancel)
            profile=json.loads((base/settings['profile']).read_text()) if settings.get('profile') else None
            notify(f'{s} • Fitting sensor clocks, calibrating and estimating ankle motion')
            tick=time.perf_counter();motion[s]=out/(s+'-motion.f32')
            prepared=fit=issue=None
            effective=dict(settings,independent=standalone or device_only,require_mount=standalone)
            for name in ('shin','shoe'):
                ordered=sorted((r for r in qc['streams'] if r['stream']==name and r['count']),key=lambda r:r['epoch'])
                if any(a['last_us']>=b['first_us'] for a,b in zip(ordered,ordered[1:])):
                    raise ValueError(f"{s} {name} epochs overlap. Keep each boot separate")
            if meta['device_id'].startswith('synthetic-'):
                job=dict(job,synthetic=True)
            if device_only or standalone:
                streams=[row for row in qc['streams'] if row['count']]
                if not streams:raise ValueError("SD contains no committed raw samples")
                lo=min(row['first_us'] for row in streams)/1e6;hi=max(row['last_us'] for row in streams)/1e6
                duration=hi-lo+.01;effective.update(device_bounds=(lo,hi),markers={},auto_led=False)
                if not 0 < duration <= 86400:
                    raise ValueError("Check MCU timestamps. Expected a single boot up to 24 hours")
                if standalone:
                    prepared=timing(stage,{},(lo,hi),independent=True)
                    settings,fit,issue=prepare(settings,job,stage,prepared[0],base,out,cache,sources,lambda p: digest(p, cancel),notify,cancel)
                    if fit and settings.get('camera_evidence'):
                        check_camera_origin(camera_evidence,settings['camera_evidence'])
                        camera_evidence=settings['camera_evidence']
                    effective.update(windows=settings['windows'], window_clock='Logger seconds')
                    if issue:warnings.append(f"{s} local only. {issue}")
                    action=settings.get('action_window_s')
                    if action:
                        last=1 if settings.get('profile') else 3
                        if not settings['windows'][last]-lo <= action[0] < action[1] <= duration:
                            raise ValueError(f"{s} action interval must be after calibration and within local recording seconds")
                elif effective.get('window_clock')=='Video seconds':
                    raise ValueError("Choose logger seconds for calibration without a video")
                if not standalone:warnings.append('Foot-only times are relative to this logger. Camera and GPS alignment are unavailable.')
            n=round(duration*100)
            if effective.get('auto_led'):
                if video is None:raise ValueError("Select the camera clip to detect filmed markers")
                notify(f'{s} • Detecting filmed LED pulses at original frame times')
                ids=effective.get('marker_ids') or [i for i,t in logged_edges(stage)]
                effective['markers']=detect((base/job['video']).resolve(),out/'source-frames.csv',effective['led_roi'],ids)
            if effective.get('window_clock')=='Video seconds':
                edge_times=dict(logged_edges(stage))
                obs=[(edge_times[k],m['pts'],m['role']) for k,m in effective['markers'].items() if k in edge_times]
                fit=clock_fit(obs)
                if not fit['withheld'] or any(not fit['low']<=from_source(t,fit)<=fit['high'] for t in effective['windows']):
                    raise ValueError("Choose calibration within independently checked LED anchors")
                effective['windows']=[from_source(t,fit) for t in effective['windows']]
            with (out/(s+'-events.json')).open('w') as events:
                events.write('[')
                def event_writer(event):
                    if events.tell()>1:events.write(',\n')
                    json.dump(event,events)
                sensor_fits={}
                r=process(stage,effective,motion[s],duration,profile,event_writer,sensor_fits=sensor_fits,prepared_timing=prepared,cancel=cancel)
                events.write(']')
            r['marker_observations']=effective['markers']
            # A mathematically exact fit still has filmed-edge quantization and FIFO uncertainty.
            quant=None if standalone else (video['frame_period_s'] if video else effective.get('marker_resolution_s'))
            r['clock']['frame_period_ms']=1000*quant if quant else None
            r['clock']['estimated_uncertainty_ms']=(1000*quant+r['clock']['residual_ms']+
                max(c['max_residual_us']/1000 for c in r['sensor_clocks'].values())) if quant else None
            if standalone:
                r.update(alignment=fit,sync_issue=issue,marker_observations=settings.get('markers',{}),
                         windows_mcu_s=settings['windows'],window_evidence=settings['window_evidence'])
            if not r['quality_counts']['valid']:raise ValueError(f"{s} has no valid motion within the clock anchors. Inspect calibration and timing.")
            stages[s+'_estimate_s']=time.perf_counter()-tick
            profile_data = dict(device=r['device'], side=s, config=meta['config'], calibration=r['calibration'])
            if settings.get('mount_id'):
                profile_data['mount_id'] = settings['mount_id']
            save(out/(s+'-profile.json'), profile_data)
            r.pop('events')
            r['integrity']=qc;r['calibration_id']=digest(out/(s+'-profile.json'));quality[s]=r
            if standalone:
                tick=time.perf_counter()
                check_cancel(cancel)
                notify(f"{s} - Writing native samples and calibrated motion")
                entry,states[s]=exchange.leg(out/'exchange',s,stage,job.get('reference'),settings,r,motion[s],sensor_fits,cancel=cancel)
                entry['sources']={Path(k).name:v for k,v in sources.items() if Path(k).parent==src}
                packages[s]=entry
                stages[s+'_tables_s']=time.perf_counter()-tick
        gps=None
        if job.get('gps') and job['gps'].get('file'):
            gps=(base/job['gps']['file']).resolve();sources[str(gps)]=digest(gps)
            if not job['gps'].get('anchors'):
                # Verify the import even if GPS cannot be merged.
                rows=sum(1 for _ in records(gps,job['gps']['unit']))
                warnings.append(f'{rows} GPS rows imported separately. Add independent crossing anchors to export synchronized GPS.')
        if standalone:
            check_cancel(cancel)
            notify('Checking exchange tables and checksums')
            exchange.publish(out/'exchange',job,packages,states)
            gps_quality=None
        else:
            from export_lvz import export
            notify('Writing native-rate LVZ and quality results')
            gps_quality=export(out/'KartPedal.lvz',motion,n,job,gps,quality)
        saved={}
        for s,v in job['legs'].items():
            saved[s]=dict(v,directory=str(raw[s]))
            if v.get('profile'):saved[s]['profile']=str((base/v['profile']).resolve())
            if v.get('chapters'):
                saved[s]['chapters']=[dict(c,file=str((base/c['file']).resolve())) for c in v['chapters']]
        save(out/'settings.json',dict(job,legs=saved,
            **({'video':str((base/job['video']).resolve())} if job.get('video') else {}),
            **({'gps':dict(job['gps'],file=str(gps))} if gps else {})))
        report=dict(synthetic=bool(job.get('synthetic')),rows=({s:v['rows'] for s,v in packages.items()} if standalone else n),video=video,gps=gps_quality,legs=quality,
                    sources_sha256=sources,warnings=warnings,stages_s=stages,elapsed_s=time.perf_counter()-wall,
                    quality_codes=['valid','missing or timing uncertain','reacquiring pose','off-axis motion'])
        save(out/'quality.json',report)
        check_cancel(cancel)
        if prepublish is not None:prepublish(out)
        check_cancel(cancel)
        out.rename(dest)
    notify('Export ready • '+str(dest/('exchange' if standalone else 'KartPedal.lvz')));return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('settings',type=Path);p.add_argument('output',type=Path);p.add_argument('--exchange',action='store_true');a=p.parse_args()
    if a.exchange:
        from outing import load_job, export
        job, root = load_job(a.settings)
        export(job, root, a.output, lambda v: print(v, flush=True))
    else:
        run(json.loads(a.settings.read_text(encoding='utf8')), a.settings.resolve().parent,
            a.output, lambda v: print(v, flush=True))
