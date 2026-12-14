# KartPedal guides

[Project home](../README.md) · [Operating checklist](../OPERATING.md) · [Physical acceptance](../TODO.md)

## Choose a starting point

| I want to… | Open |
| --- | --- |
| Run the demo without a logger | [Install and export a synthetic stint](QUICK_START.md) |
| Check the first logger | [Hardware gates, stop conditions and evidence](HARDWARE_FIRST_TEST.md) |
| Record a stint and review it on Windows | [Driver checklist](USER_GUIDE.md) · [Desktop walkthrough](USER_GUIDE.md#at-the-laptop) |
| Identify calibration windows or match a filmed LED | [Calibration and synchronization](CALIBRATION_AND_SYNC.md) |
| Process recordings through an agent | [Files to retain](KARTING_7.md#what-the-driver-hands-over) · [Headless commands](KARTING_7.md#what-the-processing-agent-does) |
| Compare laps and review video | [Exchange import](KARTING_7.md#review-and-import) · [Direct SD import](KARTING_7.md#prepare-directly-from-karting-7) · [Ankle timing](KARTING_7.md#select-ankle-timing) |
| Use LapViz Studio or a transparent strip | [Optional LVZ and video workflow](LAPVIZ_AND_VIDEO.md) |
| Recover a failed recording or export | [Troubleshooting](TROUBLESHOOTING.md) |
| Understand or change the software | [Architecture](ARCHITECTURE.md) · [Test evidence](TEST_RESULTS.md) · [Contributor checks](../AGENTS.md) |

## Repository map

| Location | What belongs here |
| --- | --- |
| [Start KartPedal.cmd](../Start%20KartPedal.cmd) | Windows launcher for the desktop and optional LVZ tools. |
| [firmware/](../firmware/README.md) | Logger source, recording format, build tools and host checks. |
| [measurement/](../measurement/README.md) | Desktop, CLI, decoder, estimator, synchronization, package validation and tests. |
| [measurement/artifacts/](../measurement/artifacts/) | Published synthetic inputs and reference exports used in regression checks. |
| [measurement/evidence/](../measurement/evidence/) | Reference scores, adapter and video checks. |
| [software-v18/](../software-v18/README.md) | Original integration harness and the shared binary decoder core still imported by the current verifier. |
| [docs/images/](images/) | [Desktop screenshots](images/desktop/), [optional LVZ screens](images/lvz/), [measurement plots](images/plots/) and the [intro diagram](images/kartpedal.svg). |

## Private files

Keep original recordings outside the checkout or under ignored `recordings/` or `imports/`. Keep one boot per logger restart. See the [outing folder example](KARTING_7.md#what-the-driver-hands-over).

The desktop writes private settings and runs under `measurement/user-data/`. Import only the completed `exchange/` folder into Karting 7. Retain the surrounding run for troubleshooting and reprocessing. Do not commit originals, private exports or saved settings.
