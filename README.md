# KartPedal 🏎️

[📚 Guides](docs/README.md) · [📋 Open batches](TODO.md) · [🔗 Exchange v1](docs/ARCHITECTURE.md)

**One outing folder → calibrated ankle motion → Karting 7 analysis**

KartPedal estimates heel-supported ankle excursion and angular rate from shoe and shin recordings on either leg. The desktop and CLI export the same reviewed clock evidence, gaps and uncertainty to Karting 7. A single logger remains useful for standalone diagnostics.

| Goal | Available route |
| --- | --- |
| Hand over a recording | [What to copy and what an agent processes](docs/KARTING_7.md) |
| Prepare an outing | [Windows desktop](docs/USER_GUIDE.md#at-the-laptop) · [Headless CLI](docs/KARTING_7.md#what-the-processing-agent-does) |
| Check a card or create an LVZ | [Windows desktop](docs/QUICK_START.md) |
| Continue development | [Software and physical batches](TODO.md) |

**Bench status · 15 December 2026.** Both bare XIAO ESP32-S3 Plus boards passed diagnostic USB flashing and heartbeat. Production firmware has been compiled. Sensor, storage, power, mounting and driving accuracy remain unqualified. [Continue the first-leg checks](docs/HARDWARE_FIRST_TEST.md)

**Standalone handoff.** Follow [exchange v1](docs/ARCHITECTURE.md) to export one or both legs without video, GPS or Studio. Open the exchange in [Karting 7 analysis](https://github.com/TimothyL96/karting-7/blob/main/docs/analysis.md) to compare angle and angular rate alongside video and GPS. Keep camera stabilization and HUD production in Karting 7. [Open checks](TODO.md) track the remaining evidence.

![Estimated ankle excursion shown on a frame of the synthetic corner replay](measurement/evidence/edited-motion-frame.jpg)

[Watch the 9.3 s edit](measurement/artifacts/final/review.mp4) · [Open the demo telemetry](measurement/artifacts/final/KartPedal.lvz) · [Get the transparent strip](measurement/artifacts/final/ankle-strip.mov)

## Try the exchange on Windows

[Install once](docs/QUICK_START.md), then launch [Start KartPedal.cmd](Start%20KartPedal.cmd). Choose **Try synthetic demo → Synchronize → Check quality**. Inspect both clocks and the missing intervals, then **Export for Karting 7 → Open exchange folder**. For real recordings choose **Open outing**. Keep the complete exchange directory together.

## Try the optional LVZ demo on Windows

1. Double-click [Start KartPedal.cmd](Start%20KartPedal.cmd). Select **LVZ tools → Load synthetic demo**, then **Process and export LVZ**.
2. When **LVZ ready** appears, select **Show finished export folder**. Each run gets its own directory under `measurement/user-data/exports/`.
3. In [LapViz Studio](https://lapviz.studio/), choose **Open a file** and select **KartPedal.lvz**. Select both laps and add **Right Ankle Excursion**. Compare the traces at the same distance.
4. For the video example, put the [4:3 source](measurement/artifacts/outing/synthetic-camera.mp4) on Resolve track V1 and the [full-length strip](measurement/artifacts/final/ankle-strip.mov) on V2, aligned at their first frame. Link them before trimming. [Video walkthrough](docs/LAPVIZ_AND_VIDEO.md)

## Where to go next

📚 [All guides](docs/README.md) · 🔧 [Bench procedure](docs/HARDWARE_FIRST_TEST.md) · 📐 [Calibration](docs/CALIBRATION_AND_SYNC.md) · 🧪 [Test evidence](docs/TEST_RESULTS.md)

The angle is heel-supported ankle excursion in degrees. A driver can change effort while holding the same pose. Brake force, pedal travel and throttle position remain outside this measurement.

The [hardware arrival guide](docs/HARDWARE_FIRST_TEST.md) contains the wiring and physical acceptance gates. The original illustrated V18 manual and purchase records are kept in the owner's local project folder.
