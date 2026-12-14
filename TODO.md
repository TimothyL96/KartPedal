# 🦶 KartPedal · Open work

See [exchange v1](docs/ARCHITECTURE.md), [software results](docs/TEST_RESULTS.md) and the [bench checklist](docs/HARDWARE_FIRST_TEST.md) for completed work and acceptance criteria. The driver owns all physical checks. Both bare boards have passed diagnostic USB heartbeat only.

**Driver sequence**  H1 Logging → H2 Fit → H3 Validation → H4 Optional study

## S01 · Software maintenance in parallel

- [ ] Review [dependency alerts](https://github.com/TimothyL96/KartPedal/security/dependabot) reported during the last push. Confirm affected manifests and runtime exposure, prioritize critical and high findings, test compatible fixes and document residual risk. This can proceed without hardware.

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
