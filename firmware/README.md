# KartPedal logger firmware

[Project home](../README.md) · [First-leg procedure](../docs/HARDWARE_FIRST_TEST.md) · [Physical acceptance](../TODO.md)

One logger records the shoe and shin sensors on one leg. Each restart begins a new boot directory and a separate clock. Copy the complete directory for [offline processing](../docs/KARTING_7.md#what-the-driver-hands-over).

**Qualification is still open.** The bare-board diagnostic heartbeat does not validate production capture. Follow the [hardware procedure](../docs/HARDWARE_FIRST_TEST.md) for the required sequence, evidence and stop conditions.

| Location | Purpose |
| --- | --- |
| [KartPedal/KartPedal.ino](KartPedal/KartPedal.ino) and [logger.cpp](KartPedal/logger.cpp) | Controller entry point and recording lifecycle. |
| [sensors.cpp](KartPedal/sensors.cpp) and [fifo.h](KartPedal/fifo.h) | Sensor configuration and sample acquisition. |
| [storage.cpp](KartPedal/storage.cpp) and [v18_format.h](KartPedal/v18_format.h) | Boot metadata, binary records, event log and journal. |
| [build.py](build.py) and [build/](build/) | Build tooling and published side-specific images. See [build evidence](../docs/TEST_RESULTS.md#reproduce-from-powershell). |
| [codec_test.cpp](codec_test.cpp) and [check_codec.cmd](check_codec.cmd) | Host-side format tests. |

When changing the recording format, review the [stream verifier](../measurement/verify-stream.mjs), [shared decoder](../software-v18/kartpedal-v18-core.mjs) and [measurement contract](../docs/ARCHITECTURE.md) together.
