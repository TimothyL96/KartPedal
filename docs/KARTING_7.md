# 🏁 From a recording to Karting 7

[Guides](README.md) · [Exchange contract](ARCHITECTURE.md#standalone-exchange-v1) · [Karting 7 desk](https://github.com/TimothyL96/karting-7/blob/main/docs/analysis.md)

Choose **Open outing**, confirm one boot per recorded side, enter calibration and filmed observations, check quality and choose **Export for Karting 7**. **LVZ tools** retains the optional LapViz workflow. One leg works without GPS, camera or LapViz.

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

Use the [project environment](QUICK_START.md). This example uses a synthetic right leg. For a real outing replace paths, assignments, reference, times, rectangle and IDs with recorded evidence.

```powershell
$python = '.\.venv\Scripts\python.exe'
$cli = 'measurement/outing_cli.py'
$root = 'measurement/artifacts/outing'
$work = "measurement/user-data/exports/$([guid]::NewGuid())"
& $python -B $cli scan $root
& $python -B $cli prepare $root "$work/review.json" --session demo --right R `
  --windows R logger 1.800027 5.000241 5.550278 11.200657 5.550278 5.820296 `
  --reference camera demo-source --chapter R synthetic-camera.mp4 0 `
  --detect R 1 66 23 14 14 "start,check,end"
& $python -B $cli export "$work/review.json" "$work/run"
& $python -B $cli verify "$work/run/exchange"
```

1. **Scan** returns relative boot paths, sides, integrity findings, stream counts, logged rises, video and RaceBox CSV choices and required decisions. Compare ambiguous assignments with notes. Isolate one intact copy of duplicates.
2. **Prepare** accepts `--left` and/or `--right` with relative boot paths. Confirm one stint and mounting at a time. Supply six seconds per side using `--windows L logger …` or `--windows R video …`. Omit reference and observation flags for local motion. See `prepare --help` for more controls. This saves settings and SHA-256 fingerprints. Calibration and alignment are checked during export.
3. **Align** with [frames or LED observations](CALIBRATION_AND_SYNC.md). For manual times repeat `--marker R ID SECONDS fit` for the outer rises and `--marker R ID SECONDS check` for the independent rise. Add `--resolution R 0.02 "50 fps first-lit frames"` only for actual 20 ms resolution. Use `--reference racebox ID` only for observations already established in RaceBox elapsed seconds. Verify direction and mounting before using `--action`.
4. **Export** rechecks originals, decodes the journal and validates the package before publication. Use a fresh destination under `measurement/user-data/`. Pass `--root NEW_FOLDER` to relink an intact outing with unchanged relative paths. First open legacy settings with the originals available. If content changed, confirm a new recording and recalibrate.
5. **Verify** the entire copied directory. Commands return JSON on stdout and diagnostics on stderr. Stop on nonzero exit. For cancellation supply `--cancel-file PATH` on scan, prepare or export and create that file to request cancellation (exit 130). Cancellation is checked between processing blocks. Retry with a new signal path and destination.

## Review and import

1. **Review.** Inspect `run/quality.json` for integrity and estimator coverage. Check each `exchange/<side>/clocks.json` for the actual reference fit, residuals, uncertainty and support. A null alignment means local only. Inspect gaps, event validity and calibration evidence. Do not use the outer job's clock summary as proof of an exchange fit.
2. **Open in Karting 7.** Select the RaceBox recording, reviewed profile, timing and linked video as available. Choose **KartPedal v1** and the whole `run/exchange/` folder. Use the matching reference ID. Keep `manifest.json`, all leg files and `intervals.csv` together. The analysis desk needs an eligible GPS lap. Without GPS, inspect the local package in KartPedal.
3. **Verify the edit.** Confirm the first, independent interior and final visible cues in each continuous span. Inspect real dropouts, action timing and both sides separately. Report what was recorded, what is usable, what remains local or uncertain and what to recapture.

### Select Ankle timing

| Actual origin | Karting 7 selection |
|---|---|
| Unknown or local logger | **Local only (quality)**. No shared trace. |
| Elapsed from the first sample of this RaceBox recording | **From first GPS sample**. Confirm the exact ID, recording and zero point. Use the existing GPS edit spans. |
| Original camera reference | **From camera cues**. Pair first, independent interior and final camera times with edit times per uninterrupted span. Bracket at least five seconds. The end points fit the map. Inspect the interior residual against 50 ms. A stop or edit requires another supported span. |
| Nonuniform retiming or individual selected frames | **Use profile spans and checks**. Supply actual frame timestamps and independent observations in the [Horizon mapping](https://github.com/TimothyL96/karting-7/blob/main/docs/horizon-telemetry.md#use-a-kartpedal-package). |

Check **Sources** before interpreting ankle channels. Camera chapter and picture offset changes leave wearable timing untouched. Edit residuals are separate from the logger uncertainty. Keep official lap results separate from GPS estimates.

### Prepare directly from Karting 7

On Windows, install KartPedal beside Karting 7 with its project environment and Node. In **Import → Prepare KartPedal SD copies**, choose **Add folder** for each available copy. Confirm the boot, calibration windows and LED timing, then choose **Check calibration and timing**. Inspect coverage, gaps and the held-out check. Choose **Export and link exchange** to keep a private copy and link the verified directory. Select GPS and original DJI files through the usual import controls. For automatic LED detection, saved mounting profiles or action candidates use the standalone app and import its exchange.

## Job fields and clock boundaries

| Field | Evidence required |
| --- | --- |
| `session_id`, `reference` | A local stint label and the exact shared time origin. Use one verified reference for both sides. Omit the reference for local-only processing. |
| `legs.L` or `legs.R` | `directory` points to the boot containing `meta.json`. The side must agree with the SD metadata. |
| `windows` | For fresh calibration, six MCU seconds in pairs for neutral, common rocking and positive movement within rocking. Use `window_clock` of `Logger seconds`. Video windows require verified camera support on that leg. The original observations and converted logger windows are kept together. |
| `markers` | Keys are actual logged marker IDs. Each value holds `pts` in the shared reference's seconds and `role`. Use two distinct outer `fit` observations and an interior `check`. Keep the check out of the fit. |
| `marker_source`, `marker_resolution_s` | Record how times were measured and the actual observation resolution in seconds. A fixed-rate 50 fps frame spans 0.020 s. Use measured presentation timestamps for variable cadence. |
| `assignment`, `geometry`, `action_window_s` | Optional candidate labels require a known role, verified positive direction and mount, at least three controlled cycles, recorded evidence and a valid action interval in local elapsed seconds from the first committed sample. Omit these claims without evidence. |

**Clock check.** The fit requires a slope strictly between 0.98 and 1.02 and residuals at most 50 ms. For shared exchange timing, each sensor fit needs check evidence. Marker resolution plus maximum marker residual, worst sensor uncertainty and 5 ms must fit within 50 ms. Keep a failed side local. Never borrow another leg's clock or infer an event from speed alone.

**Camera chapters and cuts.** Keep first-lit times from zero-based chapters separate until the relationship is verified. Use one continuous camera reference per fit. A matching label or picture offset cannot establish a mapping. Use [Ankle timing](#select-ankle-timing) and never apply the logger correction twice.

**Privacy.** Exchange files contain device and boot IDs, timestamps, source hashes and calibration evidence. Outer settings and quality files can contain absolute paths. Keep all of them local and outside Git. Share only reviewed, redacted summaries unless the driver explicitly requests otherwise.
