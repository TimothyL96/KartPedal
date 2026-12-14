# Working on KartPedal

Read the [guide index](docs/README.md), [open work](TODO.md) and [test evidence](docs/TEST_RESULTS.md). Check the working tree and current evidence before choosing a task.

- Use the [handoff guide](docs/KARTING_7.md) for supported commands, inputs and timing checks. The roadmap is the only open checklist.
- H1–H4 are driver-led. Keep software results separate from physical acceptance. The [hardware procedure](docs/HARDWARE_FIRST_TEST.md) governs sequence, thresholds and stop conditions. A diagnostic heartbeat qualifies only that diagnostic.
- Keep logging, calibration, clock fits, quality flags and exchange export independent of GPS, video and LVZ. Preserve the [v1 contract](docs/ARCHITECTURE.md) and test the consumer for changes affecting Karting 7.
- Use `python -B -m unittest discover -s measurement -p "test_*.py"` in the project environment for measurement changes. Follow the affected component's documented checks as well. Keep synthetic results distinct from field evidence.
- Record results in the owning guide. Remove completed actions from TODO.md and leave exact open checks and the next runnable batch. Keep original recordings, private exports, paths and device identifiers out of commits.
- For dependency work inspect the affected manifest, environment, runtime use and current alert evidence before changing versions. Treat inaccessible or unresolved alerts as open. Never publish private recordings, submit them to external services or copy local settings into examples.
- Measure ankle excursion and rate. Do not label these as pedal pressure, travel or throttle percentage.

## Software checks

From the KartPedal root, use the project Python environment and Node. Use a new output folder for every run.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s measurement -p "test_*.py"
.\.venv\Scripts\python.exe -B measurement/pipeline.py measurement/example-exchange.json measurement/user-data/check-v1 --exchange
```

When the sibling Karting 7 checkout is available, run the reader checks from that checkout using its Python environment.

```powershell
$env:KARTPEDAL_EXCHANGE = (Resolve-Path ../KartPedal/measurement/user-data/check-v1/exchange)
python -B -m unittest test_wearable -v
```

Test the [outing CLI](docs/KARTING_7.md#what-the-processing-agent-does) and native desktop for preparation changes. Keep the producer and consumer clocks independent. Run `python -B -m unittest discover` in Karting 7 with `KARTPEDAL_EXCHANGE` set to the fresh dual-leg example. Set `KARTPEDAL_BRIDGE=1` for the sibling processor tests and `KART7_BROWSER=1` when Playwright Chromium is installed.

Discovery excludes the separate legacy `measurement/regression.py` suite. Exercise it for affected code in a disposable copy with the documented fixtures and firmware artifacts. It writes evidence files. Compare outputs before accepting changes. Record skipped checks and prerequisites. Use the [endurance procedure](docs/TEST_RESULTS.md#endurance-and-handoff) for release validation.
