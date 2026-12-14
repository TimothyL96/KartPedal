# 🏁 From a recording to Karting 7

[Guides](README.md) · [Exchange contract](ARCHITECTURE.md#standalone-exchange-v1) · [Karting 7 desk](https://github.com/TimothyL96/karting-7/blob/main/docs/analysis.md)

**Today** the desktop can check SD integrity and export LVZ. Use the standalone command below for Karting 7. The [desktop handoff](../TODO.md) is planned. A single leg can be processed independently without GPS, camera or LapViz.

## What the driver hands over

Complete the [first-leg procedure](HARDWARE_FIRST_TEST.md) before any wearable use. After each recording, keep one private folder per stint. Preserve original filenames, boot directories and media in place. A driver can point an agent at this folder without preparing JSON.

```text
outing/
  stint-01/
    L/<device-id>/<boot-uuid>/    complete card copy including meta.json
    R/<device-id>/<boot-uuid>/    omit if absent
    camera/                      original DJI chapters in recording order
    gps/                         original RaceBox Track CSV
    timing/                      official results or timing screenshots
    notes.txt                    side, fit, seat, clip order, markers, changes
```

Record which side and boot belong together, the kart and seat, clock changes, camera stops, refits and any known faults. Include the filmed neutral hold, common rocking with its positive segment, and controlled press/return cycles. While stationary, capture complete start, middle and end LED pulses for each logger, with enough footage to identify the side and first lit frame. Keep identifiable GPS/video crossings across the session. See the [calibration walkthrough](CALIBRATION_AND_SYNC.md).

For a bench test, send only the available boot folder and observations. Keep missing sides and recordings absent. A reset starts another clock. Never concatenate boot data.

## What the processing agent does

1. **Verify.** Work from copies. Run the desktop's SD integrity check on each boot. Check side, committed records, resets, losses, clipping and gaps. Keep a failed boot intact for diagnosis. Stop on integrity failures rather than filling missing data.
2. **Prepare a private job.** In the KartPedal repository, use [the example](../measurement/example-exchange.json) as a field reference. Create `measurement/user-data/outing-job.json`. Paths resolve from the job directory. Use real evidence for every value. Remove the demo paths, IDs, timings and geometry claims. Set `synthetic` to false only for real input. Omit any absent leg.
3. **Calibrate and align.** Use the table below. Keep logger-local results when timing evidence is incomplete. A successful local export alone does not qualify alignment.
4. **Export.** From the repository root with the [project environment and Node](QUICK_START.md), use a fresh output directory inside KartPedal and outside the recording.

```powershell
.\.venv\Scripts\python.exe -B measurement/pipeline.py measurement/user-data/outing-job.json measurement/user-data/run-01 --exchange
```

5. **Review.** Inspect `run-01/quality.json` for integrity and estimator coverage. Check each `exchange/<side>/clocks.json` for the actual reference fit, residuals, uncertainty and support. A null alignment means local only. Inspect gaps, event validity and calibration evidence. Do not use the outer job's clock summary as proof of an exchange fit.
6. **Open in Karting 7.** Select the RaceBox recording, reviewed profile, timing and linked video as available. Choose **KartPedal v1** and the whole `measurement/user-data/run-01/exchange/` folder. Use the matching reference ID. Keep `manifest.json`, all leg files and `intervals.csv` together. The analysis desk needs an eligible GPS lap. Without GPS, inspect the local package in KartPedal.
7. **Verify the edit.** Confirm the first, independent interior and final visible cues in each continuous span. Inspect real dropouts, action timing and both sides separately. Report what was recorded, what is usable, what remains local or uncertain and what to recapture.

## Job fields and clock boundaries

| Field | Evidence required |
| --- | --- |
| `session_id`, `reference` | A local stint label and the exact shared time origin. Use one verified reference for both sides. Omit the reference for local-only processing. |
| `legs.L` or `legs.R` | `directory` points to the boot containing `meta.json`. The side must agree with the SD metadata. |
| `windows` | For fresh calibration, six MCU seconds in pairs for neutral, common rocking and positive movement within rocking. Use `window_clock` of `Logger seconds`. The v1 CLI ignores video, GPS and automatic LED controls. A desktop job using video seconds requires conversion through a checked fit first. |
| `markers` | Keys are actual logged marker IDs. Each value holds `pts` in the shared reference's seconds and `role`. Use two distinct outer `fit` observations and an interior `check`. Keep the check out of the fit. |
| `marker_source`, `marker_resolution_s` | Record how times were measured and the actual observation resolution in seconds. A fixed-rate 50 fps frame spans 0.020 s. Use measured presentation timestamps for variable cadence. |
| `assignment`, `geometry`, `action_window_s` | Optional candidate labels require a known role, verified positive direction and mount, at least three controlled cycles, recorded evidence and a valid action interval in local elapsed seconds from the first committed sample. Omit these claims without evidence. |

**Clock check.** The fit requires a slope strictly between 0.98 and 1.02 and residuals at most 50 ms. For shared exchange timing, each sensor fit needs check evidence. Marker resolution plus maximum marker residual, worst sensor uncertainty and 5 ms must fit within 50 ms. Keep a failed side local. Never borrow another leg's clock or infer an event from speed alone.

**Camera chapters and cuts.** The exchange uses one reference clock. Do not join first-lit times from different zero-based files until their relationship is verified. Karting 7 defaults to RaceBox elapsed seconds. A camera-relative exchange needs explicit `wearable.spans` mapping each edit span to the camera reference, with `wearable.checks` for independent cues. A matching reference label or player offset alone cannot establish that mapping. Follow the [consumer clock example](https://github.com/TimothyL96/karting-7/blob/main/docs/horizon-telemetry.md#use-a-kartpedal-package). Never add the logger correction twice. Karting 7 uses **Camera chapters** and **Sync → Anchors** for picture review. Saving those controls leaves the exchange and wearable mapping unchanged.

**Privacy.** Exchange files contain device and boot IDs, timestamps, source hashes and calibration evidence. Outer settings and quality files can contain absolute paths. Keep all of them local and outside Git. Share only reviewed, redacted summaries unless the driver explicitly requests otherwise.
