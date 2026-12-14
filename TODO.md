# 🦶 KartPedal · Open work

See [exchange v1](docs/ARCHITECTURE.md), [software results](docs/TEST_RESULTS.md) and the [bench checklist](docs/HARDWARE_FIRST_TEST.md) for completed work and acceptance criteria. The driver owns all physical checks. Both bare boards have passed diagnostic USB heartbeat only.

**End goal**  One private outing folder → reviewed calibration and clocks → one desktop or CLI export → verified Karting 7 analysis. A single logger still works independently.

[Driver handoff](docs/KARTING_7.md) · [Contract](docs/ARCHITECTURE.md#standalone-exchange-v1)

**Software sequence**  S02 → S03 → S04 → S05 → S06. The desktop currently exports LVZ. The standalone CLI already produces exchange v1.

**Driver sequence**  H1 Logging → H2 Fit → H3 Validation → H4 Optional study. Keep these evidence gates open until demonstrated.

## S02 · Prepare one outing consistently

A boot folder identifies a recording. A loose file or a matching duration cannot establish the correct side or session.

- [ ] Add folder intake and one shared preparation path for the CLI and desktop. Discover complete boots, original camera chapters and optional GPS metadata. Separate stints and refits. Confirm assignments, reject mismatched sides and repeated boots, preserve overrides and allow one leg without any other source.
- [ ] Validate job fields, units, writable destinations and relative paths up front. Keep raw inputs immutable. Reopen a saved job after relinking moved files and verify that it resolves the same source hashes. Keep existing settings readable.

## S03 · Review calibration and clocks

A valid local angle can survive a failed camera fit. Isolate measurement from the optional alignment step.

- [ ] Reuse manual marker entry and LED detection for v1 preparation. Show logged IDs, camera frames, actual presentation times, source resolution and fit/check roles. Handle missed or duplicate pulses, split clips, resets and unsupported intervals without inventing a shared clock.
- [ ] Convert video calibration windows to logger seconds only through a verified per-side fit. Preserve original observations, clock ID, converted windows and provenance. Prove manual and detected equivalents against the same fixture. Test variable cadence, known drift, failed holdout and missing timing. Apply each mapping once.
- [ ] Expose per-side role, mount, sign, cycle count and action interval with evidence. Enforce the [clock and geometry checks](docs/KARTING_7.md#job-fields-and-clock-boundaries). Reject stale calibration after refit. Preserve motion-only results when action evidence is insufficient.

## S04 · Desktop export and review

The driver should see exactly what will reach the analysis desk before accepting an export.

- [ ] Add **Export for Karting 7** alongside LVZ. Use the same validated job and exchange writer as the CLI. Show progress, cancellation, recovery, a fresh destination and **Open exchange folder**. Do not publish partial output. Keep standalone and optional LVZ workflows operational.
- [ ] Present each side's integrity, valid coverage, losses, clipping, clock support, held-out residuals and uncertainty with clear next actions. Distinguish local only, motion only, aligned candidates, synthetic fixtures and rejected inputs. Verify that one failed side cannot create joint claims.
- [ ] Exercise bench-only, one-leg, two-leg and incomplete outings. Check keyboard navigation, resizing and legibility. Self-review the actual desktop flow and correct confusing or unsafe defaults.

## S05 · Verify the downstream handoff

Matching clock labels alone cannot establish which video frames back an edited session.

- [ ] Validate the completed package before handoff, including required tables, units, hashes and synthetic provenance. Retain explicit source clock and support intervals. Surface the reference ID and give the exact consumer mapping instructions for camera and RaceBox clocks.
- [ ] Verify fresh CLI and desktop outputs in the Karting 7 reader. Compare supported rows, clock fits, mapped event times and gap masks. Exercise wrong references, tampering, missing legs, splits, trims and first/interior/final checks. Confirm measurements stay absent across loss or outside clock support. Record consumer changes separately if required.

- [ ] **Karting 7 direct import** Expose local preparation and export through the shared headless workflow. Return source choices, required calibration and clock decisions, progress, errors and a verified exchange directory. Preserve the complete v1 CSV tables and JSON metadata together. Exercise cancellation and recovery using one or two raw SD copies without hand-written job files. Karting 7 owns the browser picker and session library. Keep standalone export available.

## S06 · Release and repeatability

A new checkout must reproduce the workflow with the documented prerequisites and private outputs.

- [ ] Repeat the [software suite](AGENTS.md) and long synthetic export. Record duration, memory, coverage, throughput and regressions against [existing evidence](docs/TEST_RESULTS.md). Verify recovery from cancellation, low space and interrupted input. Check private artifacts, paths and identifiers stay out of Git.
- [ ] Verify installation, demo, real-job template and upgrade from saved settings. Update the guide index and operator workflow to match the shipped interface. Record software evidence separately from H1–H4 and list any remaining physical acceptance gaps.

## H1 · Qualify one logger

Start with the [first-leg procedure](docs/HARDWARE_FIRST_TEST.md). Establish continuous, recoverable capture before interpreting motion. The hardware guide owns the physical gate order and stop conditions.

- [ ] Follow [G0–G6 on one leg](docs/HARDWARE_FIRST_TEST.md). Verify incoming parts, BOOT, LED, 3V3, sensor identities, SDHC, production firmware and fault handling.
- [ ] Require at least 30 min integrated USB logging across two tick wraps, ≥99.9% fresh expected samples, all gaps flagged and no unexplained reset or corruption. Qualify controlled stop, power and 3 h 45 min battery endurance before wearable use.
- [ ] Review FIFO tick assignment and sensor read brackets against hardware traces when available.

## H2 · Check fit and calibration

A change of fit can move the apparent neutral point. Follow [calibration and sync](docs/CALIBRATION_AND_SYNC.md) and preserve each mounting record. Repeat H1 and H2 independently on the second side after the first passes.

- [ ] Verify measured housings, retention, clearance, stationary use and approved first practice. Require real QC and synchronized edited footage before duplicating. Repeat qualification independently for the other side.
- [ ] Recalibrate orientation after refitting. For a changed kart or seat, verify heel support, direction and usable excursion with 3–5 controlled cycles. Determine experimentally when a full repeat is needed.
- [ ] Confirm axes, scaling and rigidity before replaying a real reference. Preserve gaps and bandwidth limits. Keep leg-mounted and kart-mounted references separate. No wearable feature may depend on RaceBox.

## H3 · Validate motion against footage

Use independent visual evidence to distinguish actual ankle movement from common vibration. Record results in [test results](docs/TEST_RESULTS.md) and pass the reviewed v1 exchange to [Karting 7](https://github.com/TimothyL96/karting-7/blob/main/docs/verification.md).

- [ ] Film ≥20 controlled cycles per side and negative controls. Target ≥95% detection, p95 ≤50 ms where reference resolution permits, angle error and drift each <10% usable range, zero confident false events under common motion. Check independent alignment residuals against the initial 50 ms budget.
- [ ] Refit three times and validate three representative sessions with matched footage, including different seating where possible. Keep unsupported action classes disabled or labelled uncertain.
- [ ] Test repeatability before adding smoothness or hesitation metrics.

## H4 · Optional pressure study

Only reconsider a separate measurement if a remaining question cannot be answered by validated motion and footage.

- [ ] Revisit pressure only after useful IMU-only evidence and separate G8 qualification.
