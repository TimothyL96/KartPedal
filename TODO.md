# KartPedal open work

See [exchange v1](docs/ARCHITECTURE.md), [software results](docs/TEST_RESULTS.md) and the [bench checklist](docs/HARDWARE_FIRST_TEST.md) for completed work and acceptance criteria. The driver owns all physical checks. Both bare boards have passed diagnostic USB heartbeat only.

## One-leg qualification

- [ ] Follow [G0–G6 on one leg](docs/HARDWARE_FIRST_TEST.md). Verify incoming parts, BOOT, LED, 3V3, sensor identities, SDHC, production firmware and fault handling.
- [ ] Require at least 30 min integrated USB logging across two tick wraps, ≥99.9% fresh expected samples, all gaps flagged and no unexplained reset or corruption. Qualify controlled stop, power and 3 h 45 min battery endurance before wearable use.
- [ ] Verify measured housings, retention, clearance, stationary use and approved first practice. Require real QC and synchronized edited footage before duplicating. Repeat qualification independently for the other side.
- [ ] Review FIFO tick assignment and sensor read brackets against hardware traces when available.

## Motion and integration evidence

- [ ] Recalibrate orientation after refitting. For a changed kart or seat, verify heel support, direction and usable excursion with 3–5 controlled cycles. Determine experimentally when a full repeat is needed.
- [ ] Confirm axes, scaling and rigidity before replaying a real reference. Preserve gaps and bandwidth limits. Keep leg-mounted and kart-mounted references separate. No wearable feature may depend on RaceBox.
- [ ] Test repeatability before adding smoothness or hesitation metrics.
- [ ] Film ≥20 controlled cycles per side and negative controls. Target ≥95% detection, p95 ≤50 ms where reference resolution permits, angle error and drift each <10% usable range, zero confident false events under common motion. Check independent alignment residuals against the initial 50 ms budget.
- [ ] Refit three times and validate three representative sessions with matched footage, including different seating where possible. Keep unsupported action classes disabled or labelled uncertain.
- [ ] Revisit pressure only after useful IMU-only evidence and separate G8 qualification.
