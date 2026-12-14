"""Match filmed marker pulses by their duration and actual frame PTS. Refuse ambiguous matches."""
import csv
import json
import cv2

def logged_edges(folder, *, require_complete=False):
    with (folder/'events.jsonl').open(encoding='utf8') as f:
        return read_edges(f, require_complete=require_complete)


def read_edges(lines, *, require_complete):
    """Read the same logged pulses from a verified journal or v1 anchors."""
    rises, falls = [], {}
    for line in lines:
        event = json.loads(line)
        if not isinstance(event, dict):
            raise ValueError('Expected an event object in the marker log')
        if event.get('type') != 'marker':
            continue
        edge = event.get('edge')
        if not require_complete and edge != 'rise':
            continue
        if (type(event.get('t_us')) is not int or event['t_us'] < 0
                or type(event.get('marker_id')) not in (str, int)):
            raise ValueError('LED marker is missing its timestamp or ID')
        key, seconds = str(event['marker_id']), event['t_us'] / 1e6
        if edge == 'rise':
            rises.append((key, seconds))
        elif edge == 'fall':
            if key in falls:
                raise ValueError('Repeated LED fall. Inspect marker IDs')
            falls[key] = seconds
        else:
            raise ValueError('Unrecognized LED edge. Inspect marker log')
    if require_complete:
        for key, t in rises:
            if key not in falls or not .57 <= falls.pop(key) - t <= .84:
                raise ValueError(f'Missing or unreliable logged fall for marker {key}')
        if falls:
            raise ValueError('LED fall without a corresponding rise. Inspect marker IDs')
    return rises


def detect(clip,frame_index,roi,ids,*,minimum=3,cancel=None):
    if not isinstance(ids,(tuple,list)) or len(set(map(str,ids))) != len(ids):
        raise ValueError('Select distinct LED marker IDs in observed order')
    x,y,w,h=map(int,roi)
    if min(x,y)<0 or min(w,h)<2:raise ValueError('Select a rectangle inside the filmed LED')
    cap=cv2.VideoCapture(str(clip));edges=[];rise=None;seen_dark=False
    try:
        if not cap.isOpened():raise ValueError('Could not decode the video for LED inspection')
        if x+w>cap.get(3) or y+h>cap.get(4):raise ValueError('LED rectangle extends beyond the source frame')
        with frame_index.open() as f:
            for r in csv.DictReader(f):
                if cancel is not None and cancel.is_set():raise InterruptedError("Processing cancelled")
                ok,frame=cap.read()
                if not ok:raise ValueError('Video and source PTS frame counts disagree')
                t=float(r['elapsed_s'])
                mean=float(cv2.cvtColor(frame[y:y+h,x:x+w],cv2.COLOR_BGR2GRAY).mean())
                if mean>=175 and rise is None and seen_dark:rise=(t,int(r["frame"]))
                elif mean<=125:
                    seen_dark=True
                    if rise is not None:
                        if .57<=t-rise[0]<=.84:edges.append(rise)
                        rise=None
            if cap.read()[0]:raise ValueError('Video and PTS lengths disagree')
    finally:cap.release()
    if len(edges)!=len(ids) or len(ids)<minimum:
        raise ValueError(f'Detected {len(edges)} complete LED pulses for {len(ids)} selected IDs. Adjust the ROI or enter three frame times manually.')
    return {str(k):dict(pts=t,frame=frame,role='fit' if i in (0,len(ids)-1) else 'check') for i,(k,(t,frame)) in enumerate(zip(ids,edges))}

