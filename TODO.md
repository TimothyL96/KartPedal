# KartPedal roadmap

Decision recorded 13 December 2026. Follow these phases with the Karting 7 integration roadmap. Check off physical results only with recorded evidence. Retain the [release regressions](docs/TEST_RESULTS.md) throughout.

## 0 · Scope

- [x] Record [ownership, rationale and exchange v1](docs/ARCHITECTURE.md). Preserve V18 firmware and original recordings.
- [x] Record the diagnostic milestone separately from software acceptance.

## 1 · Standalone package

- [x] Extract the measurement result from the mandatory LVZ path. Write exchange v1 for one or both legs without requiring DJI, RaceBox or Studio. Keep the existing desktop LVZ workflow working.
- [x] Publish a synthetic example and reader tests. Round-trip rates, units, IDs, hashes, anchors, clock domains, raw sequence gaps, invalid versus zero, absent side and unsupported versions.
- [x] Compare optional LVZ against the same estimates. Keep VBO experimental because the tested round trip filled invalid angles.

## 2 · Timing and calibration

- [x] Reuse the existing clock fit per sensor epoch and per logger. Use start/end and independent interior evidence for each logger in a common reference. Separate button presses are distinct instants. Reject unsupported extrapolation and report residuals separately from timing resolution.
- [x] Verify drift, rollover, resets, missing anchors, unequal starts and interrupted sessions. When alignment fails, keep separate local results and suppress cross-foot claims.
- [x] Separate mounting calibration from fresh stationary bias and neutral.
- [ ] Recalibrate orientation after refitting. For a changed kart or seat, verify heel support, direction and usable excursion with 3–5 controlled cycles. Determine experimentally when a full repeat is needed.
- [ ] Review FIFO tick assignment and sensor read brackets against hardware traces when available.

## 3 · Disturbance tests with Karting 7

- [x] Start with synthetic whole-leg movement, common rotation, vibration, impacts, bracing, cable flex, mounting slip and changing effort at a fixed pose. Include long recordings and independent left/right drift.
- [x] Gate optional RaceBox references in Karting 7 and test synthetic disturbance amplitudes.
- [ ] Confirm axes, scaling and rigidity before replaying a real reference. Preserve gaps and bandwidth limits. Keep leg-mounted and kart-mounted references separate. No wearable feature may depend on RaceBox.

## 4 · Action candidates

- [x] Extend the neutral crossing detector to partial release and reapplication. Test neutral → 12° → 6° → 10° → neutral, interrupted dwell and no-action controls. Preserve both crossing and confirmation.
- [x] Qualify lift, throttle return, brake onset and release by foot assignment and observed geometry. Only report coasting or overlap candidates when both sides are valid and relative timing resolves the interval.
- [x] Score precision, recall, misses, false positives, signed bias, p95 timing error, drift and invalid coverage by event class. Document matching tolerances.
- [ ] Test repeatability before adding smoothness or hesitation metrics.
- [x] Keep ankle motion separate from pedal travel, force, pressure and input percentage. GPS deceleration can corroborate a candidate but cannot timestamp pedal contact.

## 5 · Consumer acceptance

- [x] Verify Karting 7 reads the package without SD parsing, retains native data across mixed rates and rejects ambiguous timing. Keep the desktop useful for independent calibration and diagnosis.
- [x] Repeat the 3 h 45 min software benchmark including export. Check peak memory, sample counts, quality masks and prior regressions.

## 6 · Physical track of work, in parallel as parts arrive

- [x] Both bare XIAO ESP32-S3 Plus boards passed diagnostic flash and USB heartbeat only.
- [ ] Follow [G0–G6 on one leg](docs/HARDWARE_FIRST_TEST.md). Verify incoming parts, BOOT, LED, 3V3, sensor identities, SDHC, production firmware and fault handling.
- [ ] Require at least 30 min integrated USB logging across two tick wraps, ≥99.9% fresh expected samples, all gaps flagged and no unexplained reset or corruption. Qualify controlled stop, power and 3 h 45 min battery endurance before wearable use.
- [ ] Verify measured housings, retention, clearance, stationary use and approved first practice. Require real QC and synchronized edited footage before duplicating. Repeat qualification independently for the other side.

## 7 · Real acceptance and deferred work

- [ ] Film ≥20 controlled cycles per side and negative controls. Target ≥95% detection, p95 ≤50 ms where reference resolution permits, angle error and drift each <10% usable range, zero confident false events under common motion. Check independent alignment residuals against the initial 50 ms budget.
- [ ] Refit three times and validate three representative sessions with matched footage, including different seating where possible. Keep unsupported action classes disabled or labelled uncertain.
- [ ] Revisit pressure only after useful IMU-only evidence and separate G8 qualification.
