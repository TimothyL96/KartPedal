# KartPedal measurement architecture

[Repository map](README.md#repository-map) · [Processing modules](../measurement/README.md) · [Logger source](../firmware/README.md)

## Integration decision · 15 December 2026

Keep two independent offline loggers, one shoe and one shin IMU per leg. Preserve V18 capture, journal recovery and the existing estimator. No phone, kart modification, RaceBox or pressure sensor is required. Treat V18 as the historical baseline. Follow the [roadmap](../TODO.md) for changes.

KartPedal owns sensor clocks, cross-leg alignment, orientation, calibrated motion, qualified action candidates and export. Karting 7 owns the shared RaceBox/DJI/wearable timeline, edits, track layout, kart classes, spatial comparisons, coaching, history and Horizon. A standalone desktop workflow remains useful for bench diagnostics and calibration. The [desktop](../measurement/desktop.py) and [CLI](../measurement/outing_cli.py) call [outing preparation](../measurement/outing.py) and the same measurement pipeline. Karting 7 can also invoke the local CLI with server-selected copies. No recording is sent to a service.

### Source and publication boundaries

- Scan complete boot folders. Verify journal extents and CRC before inspecting marker IDs. A path identifies the source, while side and boot identity come from the recording. Require driver confirmation of a shared stint. Reboot or refit starts a separate job.
- Persist settings privately with outing-relative paths and per-source SHA-256, including selected camera and calibration files. These settings have their own version. They are outside the exchange. Reopening old settings establishes a new baseline from available originals and cannot prove their previous contents.
- Recheck fingerprints and destination before export, stage on the destination volume, [validate](../measurement/package_check.py) the complete package, recheck sources, then rename. Desktop review retains a temporary run until the driver accepts it. Cancellation and failed verification leave the destination unpublished.
- Verification checks inventory, hashes, schema, units, native stream dimensions, calibration binding, grid, masks, counts, alignment and event support. For aligned legs the verifier checks complete logged LED pulses using the same duration bounds as ingestion. When frame observations are present, it also checks chapter continuity, frame order and bounds, source and elapsed timestamps, observation resolution and the shared camera origin. It cannot identify the actual first-lit frame without reviewing the original footage. Local-only legs need no camera evidence.
- Checksums detect changes relative to the manifest. They cannot authenticate a recording or certify the physical fit.

## Standalone exchange v1

Run `python measurement/pipeline.py measurement/example-exchange.json measurement/user-data/demo --exchange` with the project environment and Node. Use a fresh destination. Select only its `exchange/` directory for local import. Read the [operator handoff](KARTING_7.md) for real inputs, privacy and clock boundaries. The existing LVZ jobs continue to use the default adapter without this flag. For real jobs use the outing commands. GPS is optional context. [Synchronization](../measurement/synchronization.py) indexes selected camera chapters, detects LEDs or reads manual observations, and converts camera calibration windows once through the verified inverse fit. Failed optional alignment retains logger-based results. Unsupported camera windows require correction.

Read UTF-8 JSON and comma-separated tables with headers. Require `kartpedal/1`, declared units and matching SHA-256 digests (see `measurement/exchange.py`). The root manifest indexes L and/or R subdirectories. Within each, times are seconds from the first committed MCU sample unless marked MCU or raw. Clock ID is side/boot. Sensor clocks are keyed by stream and epoch. A missing table for a declared leg is an error. Native rows keep the V18 flags, original counts in acceleration then gyro XYZ order and calibrated hinge-frame components before pivot correction. When clock_valid is zero elapsed time falls back to MCU time for diagnosis only. Sensor configuration lives in calibration, observed rates in quality. Motion uses a separate 100 Hz grid. Estimated confidence is qualitative. Source hashes cover original SD data files. Firmware hash is as reported by the device, including synthetic placeholders. A consumer should need neither LapViz nor a firmware decoder. Keep source files immutable and available for reprocessing.

| File | Required meaning |
|---|---|
| manifest.json | Schema version, session ID, synthetic flag, processor, firmware format and reported firmware hash, source hashes, side, device and boot IDs, units, grid rate and table hashes |
| intervals.csv | Root joint candidates only where both supported roles overlap on one verified reference after uncertainty trimming. The file can contain only a header. |
| clocks.json and anchors.jsonl | Clock IDs and origins, original paired times, fit/check role, source and resolution, offset, slope, valid interval, fit and independent residuals, uncertainty and alignment status |
| calibration.json | Profile ID, device/configuration binding, mounting frame, bias, neutral, direction, geometry checks and processing thresholds |
| imu_*_e*.csv | Archival CSV per sensor with epoch, sequence, raw tick, MCU microseconds, reconstructed elapsed time, counts, calibrated axes, flags and clock validity. Preserve native sample instants. |
| motion.csv | Local elapsed time, signed excursion in degrees, rate in degrees/s, validity, reason, confidence with side, clock ID and calibration digest inherited from the manifest. |
| events.csv | Kind, crossing and confirmation times, direction, confirmation angle, candidate, uncertainty, validity and confidence. Geometry evidence comes from calibration. Label inferred actions as candidates. |
| quality.json and gaps.csv | Integrity, rates, loss, clipping, reacquisition, discarded intervals, epoch boundaries and timing limits |

Keep absent sides absent. Leave invalid values empty with explicit reasons. Zero is a valid measurement. Never interpolate across loss or resets. Export local time when independent clocks cannot be joined. Retain the original evidence so downstream edits never require re-fitting a clock already applied.

**Example** of the original camera-aligned V18 trace, abbreviated for readability. Local exchange times have a different origin.

```csv
elapsed_s,side,angle_deg,rate_deg_s,valid,reason
30.770,R,2.961562,12.651165,1,valid
63.500,R,,,0,missing_or_uncertain
```

The 30.773 s threshold crossing was confirmed at 30.820 s. Neither timestamp proves pedal contact. A consumer maps the declared clock to its own timeline once, samples valid motion for display and compares event crossings with their uncertainty.

## Current implementation · measurement and export routes

```mermaid
flowchart LR
    S[Shoe and shin BMI270] --> F[XIAO FIFO acquisition]
    F --> SD[Per-leg V18 SD journal]
    SD --> Q[Verify committed raw records]
    Q --> C[Sensor clocks and calibration]
    C --> M[Relative angle, rate, events and quality]
    V[DJI source frames and filmed LEDs] --> T[Per-clip time alignment]
    G[RaceBox UTC and track crossings] --> T
    M --> X[Standalone exchange v1]
    A[Reviewed marker pairs and reference ID] -. optional .-> X
    X --> K[Karting 7 analysis]
    M --> E[Native-rate LVZ adapter]
    T --> E
    M --> O[Transparent strip adapter]
    T --> O
    E --> L[LapViz Studio]
    O --> R[Video edit]
```

| Boundary | Implementation and contract |
|---|---|
| Capture | Each XIAO runs two independent BMI270 FIFOs at 100 Hz, ±16 g and ±2000°/s. Acquisition and SD writing have separate tasks. A short BOOT press timestamps LED edges. Controlled stop drains and closes before SAFE_OFF. [Sketch](../firmware/KartPedal/) |
| Storage | Each sensor epoch has a 48-byte header and packed 30-byte little-endian `<QII6hH` records. Preserve MCU µs, sequence, raw/inferred sensor tick, six signed counts and flags. Header and block CRC-32 cover their specified bytes. The synced journal binds contiguous block offsets and event watermarks. [Shared firmware format](../firmware/KartPedal/v18_format.h) · [Golden bytes](../software-v18/synthetic-two-laps/golden/imu_shoe_e000000.bin) |
| Ingest | The streaming verifier stages verified prefixes using bounded reads, validates boot, side, epoch, ordering, flags and close totals, and reports issues. Processing checks issues before estimation. Raw inputs retain SHA-256 fingerprints. [Streaming decoder](../measurement/verify-stream.mjs) · [Legacy recovery core](../software-v18/kartpedal-v18-core.mjs) |
| Measurement | Fit 24-bit sensor ticks per epoch to MCU read brackets. Map axes to a common anatomical frame and estimate relative rotation from calibrated shoe and shin dynamics. Interpolate across consecutive valid samples up to 30 ms. Gaps, epochs, unstable pose and off-axis motion can suppress angle and events. [Estimator and event detector](../measurement/engine.py) |
| Timing | Each logger has its own affine fit to decoded clip presentation times. GPS has an independent UTC-elapsed fit. Held-out anchors validate each fit. Logger-only mode has a local time origin. [Markers](../measurement/markers.py) · [Camera frames](../measurement/video.py) · [RaceBox](../measurement/racebox.py) |
| Publication to disk | The pipeline uses a temporary directory and publishes a complete run into a fresh destination. Native LVZ retains separate foot and GPS sample groups. The video adapter consumes the same motion and time grid. [Pipeline](../measurement/pipeline.py) · [LVZ writer](../measurement/export_lvz.py) · [Strip renderer](../measurement/overlay.py) |
| Verification | The simulator writes raw sensor recordings and the real journal. Truth is stored separately and used for scoring. Re-journalling changed gyro bytes changes estimated motion. The held-out mounting tests the same model with different mounting/noise. [Simulator](../measurement/raw_sim.py) · [Acceptance scorer](../measurement/acceptance.py) |

The desktop also offers **LVZ tools** for LapViz Studio. Karting 7 reads the [v1 writer](../measurement/exchange.py) output directly. Keep VBO experimental for wearable exchange because its tested round trip populated invalid angles. The earliest caption/CSV examples remain available in the [format experiment archive](../software-v18/integration-evidence/RESULTS.md).

The original v1 units and time origins remain unchanged. The optional manifest field `reference_kind` identifies `camera` or `racebox` when known. Older or synthetic packages can leave it absent or null. Confirm the origin explicitly. Additive evidence includes per-leg `window_evidence`, `mount_id`, `camera_evidence` and a timing issue where applicable. Relative paths, absolute paths and the verified reference clock have distinct roles. Renaming media does not establish a clock.

## Applying clock evidence

Exchange and logger-only estimation reserve a middle FIFO anchor per epoch when at least three exist. Sensor reports give the unwrapped tick fit in MCU microseconds, bracket plus maximum residual and independent check. Camera LVZ retains its original sensor fit for compatibility. Missing sensor fits mask samples. Failed journal checks prevent publication. Keep interrupted originals for integrity review.

Supply a common reference ID and each logger's own marker IDs, observed pts in reference seconds, fit/check roles and marker_resolution_s. Match distinct LED rises independently. Null alignment leaves local data only. Otherwise MCU seconds = elapsed_s + origin_mcu_s. Apply reference seconds = MCU seconds × slope + offset_s once within [low, high] MCU seconds. The screening budget combines marker resolution, maximum logger residual, worst sensor uncertainty and half a grid step. Require an interior independent check and ≤50 ms. This is an estimate pending measured FIFO latency.

Refit or suspect movement requires full common rocking and labelled direction again. A matching profile reuses orientation and lever only. Each session remeasures stationary gyro bias and subtracts fresh differential neutral tilt. Check heel support, sign and range over 3–5 controlled cycles after seating changes. Recalibrate on failed checks.

## Action evidence

Set each leg's assignment to brake or throttle only after checking that positive ankle motion corresponds to application. Supply geometry with mount_checked and positive_verified true, cycles ≥3 and a nonempty evidence reference. Set action_window_s to the reviewed local interval outside calibration. Action candidates also require supported crossing and confirmation on a checked reference. Otherwise events retain generic motion labels only. Reject suspect mounts during review. Sagittal slippage can look identical to action. A fixed pose with changing force is unobservable.

The default detector requires 3° onset, 1.5° neutral and 40 ms dwell. After onset, a fall of 3° from the running maximum suggests release or lift. A subsequent rise of 3° from the minimum suggests reapplication. Invalid rows cancel pending changes. Events give interpolated crossing and later confirmation, signed direction, angle at confirmation and optional timing uncertainty in the shared reference. All labels are candidates. An empty uncertainty means local timing only.

Root intervals.csv contains only joint candidates in reference seconds. Both assignments, valid aligned observations and a sustained state are required. Trim each leg's runs by its uncertainty at both ends before intersection. Both below the neutral threshold suggests coasting, both above onset suggests overlap. Omit ambiguous intervals. No angle represents pedal travel, force, pressure or input percentage. GPS deceleration cannot timestamp contact.
