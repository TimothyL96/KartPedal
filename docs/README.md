# 📚 KartPedal guides

[Project overview](../README.md) · [Open batches](../TODO.md) · [Operator checklist](../OPERATING.md)

**Record → Calibrate → Check clocks and gaps → Export v1 → Review in Karting 7**

| When | Open |
|---|---|
| Give an agent a recording or export for Karting 7 | [Outing handoff, commands and clock choices](KARTING_7.md) |
| First launch or a fresh PC | [Quick start and installation](QUICK_START.md) |
| The parcel arrives | [First hardware test, wiring and side-specific flashing](HARDWARE_FIRST_TEST.md) |
| Packing for practice or processing a card | [Desktop exchange walkthrough and track checklist](USER_GUIDE.md) |
| Choosing calibration windows or matching markers | [Calibration and synchronization, with worked examples](CALIBRATION_AND_SYNC.md) |
| Reading angle, timing, gaps or a lap comparison | [Telemetry, LapViz and the Resolve edit](LAPVIZ_AND_VIDEO.md) |
| A diagnostic fails or a recording is incomplete | [Troubleshooting and recovery](TROUBLESHOOTING.md) |
| Reproducing the engineering checks | [Architecture](ARCHITECTURE.md) · [Software release checks and physical gates](TEST_RESULTS.md) |

## Ownership and handoff

- `firmware/` owns capture on the logger. Follow the hardware guide before physical use.
- `measurement/` contains the desktop launcher target `app.py`, standalone processing and tests. Keep private recordings and exports in ignored local storage.
- `software-v18/` archives the first integration experiment. Use the current measurement workflow for LVZ and v1 exports.
- [Exchange v1](ARCHITECTURE.md) defines the producer contract. [Karting 7 analysis](https://github.com/TimothyL96/karting-7/blob/main/docs/analysis.md) consumes the exchange and owns maps, video review and production.

Use [test results](TEST_RESULTS.md) for completed checks. Keep remaining actions in the [batch tracker](../TODO.md).
