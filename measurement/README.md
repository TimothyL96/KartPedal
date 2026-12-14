# KartPedal measurement software

[Project home](../README.md) · [Windows setup](../docs/QUICK_START.md) · [CLI examples](../docs/KARTING_7.md#what-the-processing-agent-does) · [Test instructions](../AGENTS.md#software-checks)

Run commands from the repository root. The desktop and CLI use the same outing preparation and exchange writer. Python 3.12 runs the processing pipeline. Node verifies the V18 journal and binary records.

| Stage | Source | Responsibility |
| --- | --- | --- |
| Open | [app.py](app.py), [desktop.py](desktop.py), [desktop_controls.py](desktop_controls.py), [desktop_review.py](desktop_review.py) | Launch, review and publish a checked run. |
| Prepare | [outing_cli.py](outing_cli.py), [outing.py](outing.py) | Discover boots and optional media, confirm sides, save fingerprints and relink moved sources. |
| Decode | [verify-stream.mjs](verify-stream.mjs), [shared core](../software-v18/kartpedal-v18-core.mjs) | Check headers, journal commitments, sequence and CRC. |
| Align | [markers.py](markers.py), [video.py](video.py), [synchronization.py](synchronization.py) | Pair logged pulses with observed times or original presentation frames and test the independent cue. |
| Estimate | [engine.py](engine.py), [actions.py](actions.py) | Reconstruct sensor clocks, calibrate and estimate angle, rate and supported action candidates. |
| Export | [pipeline.py](pipeline.py), [exchange.py](exchange.py), [package_check.py](package_check.py) | Stage and validate a complete [v1 package](../docs/ARCHITECTURE.md#standalone-exchange-v1) before publication. |
| Optional adapters | [racebox.py](racebox.py), [export_lvz.py](export_lvz.py), [overlay.py](overlay.py) | Support the separate [LVZ and video workflow](../docs/LAPVIZ_AND_VIDEO.md). |

## Data and checks

- [artifacts/outing/](artifacts/outing/) contains synthetic boots, camera footage and GPS data. [example-exchange.json](example-exchange.json) supplies the demo observations. Never apply them to a real stint.
- [raw_sim.py](raw_sim.py) generates fixtures. [acceptance.py](acceptance.py) scores the synthetic reference. [benchmark.py](benchmark.py) measures throughput and memory.
- Run the [discovered tests and separate legacy regression](../AGENTS.md#software-checks) in the documented environments. Use a disposable copy for scripts that rewrite evidence.
- Use ignored `user-data/` for private work. [Saved work and exports](../docs/USER_GUIDE.md#what-carries-over) lists the generated folders.
