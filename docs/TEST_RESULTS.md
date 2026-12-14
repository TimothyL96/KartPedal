# ✅ Software release results

## Release verification · 15 December 2026

**S01–S06 software checks passed with generated recordings.** [Outing preparation](#outing-preparation-and-timing--15-december-2026) · [Desktop evidence](#desktop-and-exchange-review--15-december-2026) · [Karting 7 interoperability](#karting-7-interoperability--15-december-2026). Start [H1 on one logger](HARDWARE_FIRST_TEST.md) before any wearable trial. No physical devices were accessed during this review.

| Check | Result |
|---|---|
| Installation | Windows, Python 3.12.7 with Tk, Node 24.24.0. Clean environment, binary wheels, pip check, FFmpeg 4.2.2. The clone reported a Git LFS post-checkout warning. The working tree was intact, LFS pull succeeded with clone protection enabled, the CLI example verified and five desktop tests passed there. A second environment installed from 15 local wheels with `--no-index`, passed pip check and exported the demo. |
| Regression | 40 discovered measurement tests and 17 legacy tests in a disposable copy passed. The eight archived synthetic side/mount scores reproduced the reference report byte for byte. The 89-test Karting 7 run included the actual desktop exchange, CLI bridge and Chromium. |
| Recovery | Exercised relinking, changed inputs, unselected boot protection, invalid paths and units, missing tables, cancellation during file hashing, staging, preview and bridge import, damaged journals and failed holdout. Simulated insufficient free space and a disk-full error during publication. Failed exports left no destination. A forced process kill may leave unpublished scratch data. |
| Endurance | The [benchmark command](#endurance-and-handoff) processed 13,500 synthetic seconds from one logger. 2,699,917 native samples in 30.20 s (about 89,400 samples/s), 157.5 MiB combined working set sampled at 100 ms. Decode 3.13 s, estimate 7.11 s, table writing 15.33 s. Previous v1 measurement 29.54 s and 150.5 MiB. The current path adds source and package checks. Timings are single observations. |
| Coverage | 1,350,091 local rows, 1,349,424 valid (99.951%), 113 missing or uncertain, 545 reacquiring, 9 off axis. Unchanged counts. The actual reader loaded all rows and returned no aligned readings or joint intervals for this unreferenced recording. This is software coverage, separate from physical freshness. |
| Privacy | Git ignore checks covered `recordings/`, `imports/` and private runs under `measurement/user-data/`. Only the historical synthetic benchmark is tracked under user-data. No recording, installation, generated exchange, device build or local settings were added. |

## Earlier release evidence

**27 November 2026 · Windows.** The release passed its software checks using synthetic SD recordings. The results below describe that release.

**Physical update · 13 December 2026.** The operator reported diagnostic USB flash and heartbeat on two bare boards. Production firmware has not been flashed. No sensor, storage, power, wearable or driving gate is qualified. See [first-leg checks](HARDWARE_FIRST_TEST.md).

The public-release pass covers 17 regression tests. New cases exercise a torn event tail and closed logs with missing or empty sensor streams. The desktop test switches between logger and camera timelines, processes both, and compares every camera-aligned LVZ member with the reference.

All 17 tests also passed in a fresh GitHub checkout of `2bb4a09`. The checkout contained all 165 local documentation link targets. The downloaded 288,171,189-byte overlay matched its Git LFS SHA-256.

| Release check | Observed result |
|---|---|
| Fresh desktop environment and normal launch | Installed the project Python requirements into a fresh local environment. Launched **Start KartPedal.cmd**, clicked **Load synthetic demo** and **Process and export LVZ**, and saw **LVZ ready**. [Inputs](images/lvz/desktop-inputs.jpg) · [Quality](images/lvz/desktop-quality.jpg) |
| Native LVZ | The GUI, CLI and reference outputs had identical content in every archive member. 14,400 foot rows at 100 Hz, 3,520 GPS rows at their own rate, two laps. Both motion files, event files and frame index also matched. [Integration evidence](../measurement/evidence/release-integration.json) |
| Reproducible firmware | Two clean builds per side on this Windows path and toolchain. Application, bootloader, partitions and merged flash image all matched their same-side counterparts. L and R have distinct applications. Arduino CLI 1.2.2, ESP32 3.3.5 and pinned Bosch SensorAPI. [First hashes](../firmware/build/clean-1.sha256) · [Second hashes](../firmware/build/clean-2.sha256) |
| Firmware contract and pin review | The compiled host codec reproduced the 108-byte original golden fixture byte-for-byte. Host tests covered the FIFO parser, button classification and cached SD diagnostic success/failure. Replays performed one probe per boot. Source pin assignments matched the V18 wiring table. [Host test](../firmware/codec_test.cpp) · [Wiring](HARDWARE_FIRST_TEST.md) |
| Regression | 15/15 stage tests passed, including the 36 original decoder checks and 25 fixture/adapter checks. Exercised corruption, reset epochs, changed gyro bytes, missing side, profile reuse, independent clocks, GUI errors, native LVZ and video. [Executed suite](../measurement/evidence/release-regression.log) |
| Exported video | Re-rendered the full strip and five-cut review. Compared every decoded frame against the supplied media. All 7,200 RGBA strip frames and 465 RGB edit frames matched. Alpha spanned 0–255. Six LED rises agreed with the edit map within one 50 fps frame. [Frame evidence](../measurement/evidence/video-check.json) |
| Endurance workload | 3 h 45 min synthetic, one logger, two sensors, 2,699,917 records → 1,350,000 foot rows. This release run took **21.37 s**, with **147.4 MiB** peak sampled combined process memory. Decoder 3.04 s, estimation 8.04 s. This measures PC processing. [Benchmark and memory trace](../measurement/user-data/exports/release-endurance/benchmark.json) |
| Input preservation | SHA-256 matched before and after for all 22 checked source files, including the original V18 HTML, both demo SD trees, source video/GPS, golden fixture and genuine vendor CSV. [Fingerprints](../measurement/evidence/release-source-hashes.json) |

## Measurement results

Four synthetic mountings, including the held-out mounting, passed on both sides. Deliberately interrupted cycles count as misses. Event timing compares estimated crossings to the corresponding synthetic crossings.

| Metric | V18 target | Across the eight side/mount cases |
|---|---|---|
| Detection | ≥95%, ≥20 cycles per side | Left 96.36%, right 96.72%, 28–31 onset cycles per side per mounting |
| p95 event timing error | ≤50 ms | 3.95–20.97 ms |
| Angle error and neutral drift | Each <10% usable range | RMSE 0.022–0.112°, worst angle error 0.182°, largest absolute neutral drift 0.111° |
| Common movement | No confident relative event | Zero false events, maximum common-motion error 0.132° |
| Missing samples | Suppress invalid measurements | No numeric angle in the scored dropout, no extra confident driving events |

[Per-side scores and misses](../measurement/evidence/synthetic-accuracy.json) · [Worked plots](CALIBRATION_AND_SYNC.md)

## External applications and remaining gates

| Tested | Requires further evidence |
|---|---|
| Local Studio opened the estimated channels, compared two laps and displayed both gauges. | Studio re-export previously reduced their sampling rate. Retain the original LVZ. [Actual Studio screenshot](../measurement/evidence/studio-final-local.jpg) |
| Imported 32,856 genuine RaceBox CSV rows and checked seven lap durations. The synthetic outing separately exercised independent GPS alignment. | A real RaceBox/DJI outing with verified shared crossings is required to qualify that alignment on track. [Vendor import](../measurement/evidence/racebox-import.json) |
| LapViz’s hosted editor exported a transparent 55.48 s VP9 example with a public steering channel. The local KartPedal two-foot ProRes strip passed alpha and timing checks. | Hosted two-foot rendering remains unverified under the keep-off-rankings constraint. An actual Resolve import/edit/render is also unverified. Neither blocks local LVZ processing or strip generation. [Video evidence](LAPVIZ_AND_VIDEO.md) |
| Both flashable binaries compile and their shared codec runs on the host. | Board boot/flash, electrical safety, SD power and integrity, loaded battery behavior and stop deadlines, mounting/refit, real event accuracy and end-to-end edited practice all require physical evidence. [G0–G8](HARDWARE_FIRST_TEST.md) |

## Reproduce from PowerShell

Run from the project root after [desktop setup](QUICK_START.md). The compiler is already present here. On another Windows machine the first command provisions its pinned toolchain inside KartPedal. Host codec compilation uses the installed MSVC x64 C++ tools. The build commands do not upload.

~~~powershell
python -B firmware/build.py --provision
python -B firmware/build.py --side both --clean
.\firmware\check_codec.cmd
.\.venv\Scripts\python.exe -B measurement/regression.py
.\.venv\Scripts\python.exe -B measurement/acceptance.py
~~~

For the endurance repeat, select a fresh destination. Fresh destinations are required by the pipeline to protect earlier exports.

~~~powershell
$run = "measurement/user-data/exports/endurance-$(Get-Date -Format yyyyMMdd-HHmmss-fff)"
.\.venv\Scripts\python.exe -B measurement/benchmark.py measurement/artifacts/endurance-final/job.json $run
~~~

Windows installation, project-local compiler provisioning with the core already present, build, port listing, QC, processing, overlay rendering, accuracy and benchmark commands ran on this PC. Upload and serial diagnostics require a connected XIAO and were deliberately left for arrival. [Older integration evidence](../measurement/evidence/RESULTS.md) · [Home](../README.md)

## Exchange v1 software checks · 14 December 2026

Run `python -B -m unittest discover -s measurement -p "test_*.py"` in the project environment. The synthetic outing scorer uses independent truth in seconds 30–142 and matches the nearest unused same-class crossing within 100 ms. Drift is last minus first signed error. Each class below had precision 100%, zero false positives and one miss around lost data. Invalid coverage was 0.82% on L and 1.56% on R.

| Candidate | Recall % | Bias ms | Absolute p95 ms | Drift ms |
|---|---:|---:|---:|---:|
| Brake onset | 96.43 | 4.20 | 8.07 | 1.70 |
| Brake release | 96.30 | -0.01 | 0.69 | 0.96 |
| Brake neutral | 96.30 | -6.65 | 11.90 | -2.96 |
| Throttle return | 96.77 | -3.79 | 8.01 | 8.24 |
| Lift | 96.67 | -0.14 | 0.82 | -0.18 |
| Throttle neutral | 96.67 | 5.64 | 11.40 | -14.97 |

Separate ideal angle test, 20 repeats of 0→12→6→10→0°. Reapplication precision and recall 100%, zero misses, false positives and invalid coverage, bias, p95 and drift effectively zero at grid-aligned crossings. This tests detector logic only. Joint intervals are checked for gap exclusion. No physical class has passed acceptance.

### Endurance and handoff

Run `python -B measurement/benchmark.py measurement/artifacts/endurance-final/job.json measurement/user-data/benchmark-v1 --exchange` into a fresh destination. The 13,500 s synthetic R job exported 2,699,917 native samples and 1,350,091 local rows in 29.54 s with 150.5 MiB sampled peak combined RSS at 100 ms intervals. The logger runs 67 ppm fast, so its local span differs from the reference duration. Counts were 1,349,424 valid, 113 missing or uncertain, 545 reacquiring and 9 off-axis. After timing, checksum and CSV mask verification passed. Karting 7 independently loaded the full package and correctly omitted shared claims without marker resolution or a reference ID. The two-leg demo separately exercises aligned events.

All 17 existing regressions and seven additional tests passed. Hardware remains at the bare-board heartbeat milestone. Follow [first-leg evidence](HARDWARE_FIRST_TEST.md) and the physical roadmap before wearable trials.


## Handoff review · 15 December 2026

The project environment passed all seven discovered measurement tests, including a temporary two-leg exchange and single-leg export. Karting 7 passed four wearable reader tests with the saved synthetic exchange, including its producer check. The separate 17-case legacy regression and long export were not repeated in this documentation review. See [software checks](../AGENTS.md#software-checks).

At the start of this review the desktop exported LVZ. Exchange v1 ran from the CLI. That version skipped video, GPS and automatic LED lookup. The [operator handoff](KARTING_7.md) describes the required inputs. Hardware status remains unchanged.

## Dependency review · 15 December 2026

The GitHub Dependabot API listed 54 open alerts against Pillow 10.4.0 in `measurement/requirements.txt` (4 critical, 34 high, 16 medium). All listed fixes are covered by the 13.0.0 pin. The desktop generates thumbnails from decoded arrays and the strip draws on new RGBA buffers. Regression reads a bundled PNG. No direct FPX, TIFF, EPS or PDF import is required. Use trusted original media, a private output folder and a trusted Python and Node installation. Alert coverage does not certify bundled codecs, system tools or all transitive dependencies.

The Python 3.12 Windows wheel installed, pip check passed, seven baseline tests and 17 disposable legacy regressions passed, including GUI LVZ and transparent video checks. The imaging smoke test exercises scaling and alpha text with the updated library.


## Outing preparation and timing · 15 December 2026

After the Pillow push, a fresh Dependabot API query returned zero open alerts. The initial seven outing tests passed for discovery, duplicate and damaged boots, relinking, legacy settings, wrong units and sides, cancellation, low space, mutation before publication and the single-side CLI. The synthetic scan found both boots and their three rises, one camera clip and the RaceBox CSV. The original-file right LED example produced 14,147 valid rows with estimated uncertainty 25.236 ms and drift −66.996 ppm.

Eleven synchronization tests cover camera PTS, split and stopped chapters, checked window conversion, failed holdout, profile and calibration boundaries, missing evidence and interruption. See [calibration checks](CALIBRATION_AND_SYNC.md). Physical FIFO latency, motion accuracy and actual event classes remain unqualified.

## Desktop and exchange review · 15 December 2026

Five Tk tests exercise the real writer, cancellation, failed holdout on one side, post-review source mutation, legacy LED settings, refit selection, relinking and first-lit frame stepping. [Start screen](images/desktop/outing.png) and [driver workflow](USER_GUIDE.md#at-the-laptop). Inspection at 1030 × 780, 720 × 700 and a 720 × 510 ready state covered light and dark themes, focus traversal, scrolling, partial recordings and recovery. Narrow marker controls and near-zero axis labels were corrected. No assistive technology or field session was used.

A visible two-leg demo and fresh headless export produced 20 byte-identical files including the manifest. Normalizing numeric action bounds and calibration key order removed a digest mismatch between equivalent settings. Both copies passed 11 Karting 7 wearable tests each. The optional LVZ keeps its original profile digest when no mount ID is present.

## Karting 7 interoperability · 15 December 2026

The reader changes in `53ed62b` and `2b5144e` and direct intake in `4747c88` passed 89 Karting 7 tests without skips. Enable the producer, browser and bridge checks in [AGENTS.md](../AGENTS.md). The native desktop exported the synthetic example. First-generation v1 resolution metadata was checked separately.

| Generated evidence | Result |
|---|---|
| Left only, right only and both | At reference 31.85 s the fixture measured +3.9307° left and +21.0983° right. Both were unavailable at 63.6 s and outside supported time. Only the pair produced joint candidates (51). The reader mapped crossings before their confirmations and rendered a synthetic HUD frame. |
| Corrupt or inconsistent packages | Removed tables, altered hashes, wrong origins, unsupported event intervals and invalid geometry were exercised. A bad fit on one side cannot produce joint claims. |
| Camera and GPS origins | Explicit cue spans cover edits, trims, stops and independent checks. Picture offset changes leave wearable timing unchanged. Chromium review at 390 and 1280 px exposed clipped labels and repeated warnings. A 200 ms failed check and corrected −15 ms check exercised recovery. |
| Direct SD import | Separate copied boots, local one-leg publication, missing evidence, source changes, interrupted copy, cleanup and retry went through the sibling CLI. The browser test substituted the native folder picker. The standalone import still works without a processor. |

See the [desk workflow](https://github.com/TimothyL96/karting-7/blob/main/docs/analysis.md#prepare-copied-logger-recordings). No field timing, driver technique or actual production video was qualified.

## Exchange evidence review · 15 December 2026

Recomputed checksums previously allowed an aligned package to pass with missing pulse edges or contradictory frame metadata. Verification now pairs logged rises and falls and checks camera evidence against the chapter and reference clocks. The negative tests cover a missing rise or fall, an invalid chapter or frame, inconsistent source and elapsed timestamps, and a changed observation resolution. These checks apply to aligned legs. A failed optional fit can still leave usable local motion.

The project suite passed 42 tests, the disposable legacy run passed 17, and Karting 7 passed 100 with the bridge, browser and fresh producer package enabled. All 20 files in the generated dual-leg example matched the earlier release byte for byte. An older v1 example and a synthetic camera detection export also verified. No physical recording or device was used.
