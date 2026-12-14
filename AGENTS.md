# Working on KartPedal

Read the [guide index](docs/README.md), [open work](TODO.md) and [test evidence](docs/TEST_RESULTS.md). Check the working tree and current evidence before choosing a task.

- S01 can proceed independently. H1–H4 are driver-led. The [hardware procedure](docs/HARDWARE_FIRST_TEST.md) governs sequence, thresholds and stop conditions. A diagnostic heartbeat qualifies only that diagnostic.
- Keep logging, calibration, clock fits, quality flags and exchange export independent of GPS, video and LVZ. Preserve the [v1 contract](docs/ARCHITECTURE.md) and test the consumer for changes affecting Karting 7.
- Use `python -B -m unittest discover -s measurement -p "test_*.py"` in the project environment for measurement changes. Follow the affected component's documented checks as well. Keep synthetic results distinct from field evidence.
- Record results in the owning guide. Remove completed actions from TODO.md and leave exact open checks and the next runnable batch. Keep original recordings, private exports, paths and device identifiers out of commits.
- Measure ankle excursion and rate. Do not label these as pedal pressure, travel or throttle percentage.
