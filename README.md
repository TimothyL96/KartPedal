# KartPedal

![Shoe and shin sensors with a synthetic right ankle trace. The shaded interval has no usable measurement.](docs/images/kartpedal.svg)

**KartPedal records ankle motion for rental karting.** Two motion sensors on each recorded leg track how the shoe moves relative to the shin. After a stint, open the copied recordings to estimate ankle excursion in degrees and angular rate in degrees per second.

One leg works on its own. Processing runs locally and offline after installation. GPS, video and LapViz are optional. [Karting 7](docs/KARTING_7.md#review-and-import) brings the measurements together with RaceBox, DJI footage, laps and HUD production.

[Install on Windows](docs/QUICK_START.md#install-on-another-windows-pc) · [Driver guide](docs/USER_GUIDE.md) · [Agent commands](docs/KARTING_7.md#what-the-processing-agent-does) · [All guides](docs/README.md)

## Try it without hardware

1. After [setup](docs/QUICK_START.md), double-click [Start KartPedal.cmd](Start%20KartPedal.cmd) and choose **Try synthetic demo**.
2. Keep the example calibration windows. Select **Synchronize → Check quality**. Review each leg’s coverage, independent timing check and gaps.
3. Choose **Export for Karting 7 → Open exchange folder**. Import the entire `exchange/` directory in Karting 7.

![Synthetic left leg quality review showing logged marker checks, missing samples, ankle angle and angular rate](docs/images/desktop/quality.png)

The screenshot shows the demo’s left leg with camera frame detection enabled. The default demo uses saved observations. In the right leg trace above, motion is unavailable from 63.30 s until tracking resumes at 65.05 s. A blank interval is different from a measured zero.

## Process an outing

| Starting point | Next step |
| --- | --- |
| Copied logger folders | [Open outing](docs/USER_GUIDE.md#at-the-laptop), confirm the stint and side, then review calibration and timing. |
| Already in Karting 7 | [Prepare KartPedal SD copies](docs/KARTING_7.md#prepare-directly-from-karting-7) to check and link an exchange from the desk. |
| Working with an agent | [Hand over the original files and notes](docs/KARTING_7.md#what-the-driver-hands-over). The CLI creates settings and verifies the export. |
| Using LapViz or Resolve | [Try the optional LVZ workflow](docs/QUICK_START.md#optional-lvz-example) or [watch the synthetic edit](measurement/artifacts/final/review.mp4). |

**Measurement limits.** The same ankle pose can correspond to different effort. Action labels are candidates. These sensors cannot establish pedal contact, brake pressure, pedal travel or throttle percentage. Without a verified clock fit, motion stays on the logger’s own timeline.

## Readiness

The [software checks](docs/TEST_RESULTS.md) use synthetic recordings. Two bare controllers passed diagnostic USB heartbeat checks. Sensor capture, storage, power, mounting and driving accuracy still require [first-leg qualification](docs/HARDWARE_FIRST_TEST.md). Follow the [physical acceptance stages](TODO.md) before wearable use.

## Repository

[Folder map](docs/README.md#repository-map) · [Measurement software](measurement/README.md) · [Firmware](firmware/README.md) · [Exchange v1](docs/ARCHITECTURE.md#standalone-exchange-v1) · [Contributor checks](AGENTS.md)
