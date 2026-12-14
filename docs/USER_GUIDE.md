# Record and review a karting stint

For a software-only trial, jump to [At the laptop](#at-the-laptop) and use the synthetic demo. For a physical outing, first complete the applicable [bench and stationary fit gates](HARDWARE_FIRST_TEST.md). Start with the side that qualified. A second side can join later.

## Night before and at the kart

- [ ] Charge the qualified, inspected cell off-body in maintenance. Check the DJI and RaceBox, their storage, the qualified FAT32 card, cable retention and available runtime.
- [ ] Insert the card and connect the shoe loom with the pod powered off. Label the outing, track direction, kart and side. Record any refit or changed clothing layer.
- [ ] Put the shoe sensor on the marked forefoot position and the pod on the marked lateral shin. Secure both lace contacts and shin restraints. **Keep straps clear of LED, BOOT and latch.** Sit, steer, press, release and check entry/exit. Stop for interference, discomfort or a loose lead.
- [ ] USB disconnected, BOOT released, latch on. Look for the RECORD heartbeat after the startup grace. Start RaceBox and confirm it is recording. **Start DJI before the filmed calibration cycles.** Include the foot, shin and reference movement in the calibration view.
- [ ] While stationary, film a complete short-press marker for each logger with its identity visible or recorded in your notes. Record neutral, common rocking, positive-direction interval and controlled press/return. Note the clip and times. [Calibration walkthrough](CALIBRATION_AND_SYNC.md)

## During a stint and between sessions

- [ ] Drive with the loggers recording locally. Leave the controls alone while moving. At a safe stationary break, film a separate middle marker for each side. Capture identifiable track crossings for independent GPS alignment.
- [ ] Before stopping DJI, film the complete end pulses. Hold BOOT ≥2 s to stop each logger. Steady LED permits latch-off. Triple flash permits latch-off with a potentially incomplete recording. Stop DJI and RaceBox and note their session names.
- [ ] For another stint, cold-start a **new boot folder per device**, start the recorders, repeat reference movements and capture its own anchors. Mark device, boot, side, clip and refit together. Treat a DJI file split as a separate source clip.

## At the laptop

![KartPedal outing preparation with keyboard focus on Open outing](images/desktop/outing.png)

For a first run, launch [KartPedal](../Start%20KartPedal.cmd), choose **Try synthetic demo** and keep the example settings. Select **Synchronize → Check quality → Export for Karting 7 → Open exchange folder**. The demo includes intentional losses. It uses a named synthetic reference for compatibility with the CLI example.

1. **Open outing.** Copy the complete boot directories into one private folder. Include original camera chapters, GPS, results and fit notes when available. Keep separate stints in subfolders. Choose **Open outing…** or press Ctrl+O on the start screen. A single boot works too.
2. **Review recordings.** Check the suggested side, device and stint against your notes. Select one boot per available leg. Choose **Omit** for an unused side. If duplicate boots appear, isolate one verified copy before continuing. **Confirm recordings** verifies the selected journals and loads sensor previews. A damaged copy stays unavailable.
3. **Calibrate.** Enter a fresh neutral interval, common rocking interval and positive segment inside rocking. Each pair is start then end. The preview shows up to 6,000 samples per sensor from its first recorded epoch in logger seconds. Its shaded intervals use that clock only. **Video seconds** requires a verified camera fit covering every boundary. [Calibration examples](CALIBRATION_AND_SYNC.md)
4. **Review the mounting.** Keep **Motion only** unless direction, mounting, heel support and three or more controlled cycles are documented. Expand **Mount and action evidence** to record the mount, refit, role, checks, cycles and supporting notes. Use elapsed seconds from the first committed sample for the action interval. Repeat calibration after a refit. A candidate never establishes pedal contact, travel or force.
5. **Synchronize.** Use the options below. Choose **Save work** to preserve settings locally. To continue later choose **Open saved…** or a recent entry. If you moved the folder, use **Relink folder** and select the moved root. On a fingerprint mismatch restore the exact originals or begin again with the replacement recordings.
6. **Check quality.** Review coverage and clock status for every side. Scroll through the marker checks, residuals, uncertainty, support limits, angle and rate. Traces are sampled for display. Tiny gaps may be narrower than a pixel. Check gap counts and the exported tables. **Edit timing** returns to the observations. Use **Cancel** or Esc during processing and allow the current operation to finish.
7. **Export for Karting 7.** The review uses a temporary directory. Export rechecks the recording fingerprints and exchange before publishing the reviewed run in a fresh folder. Choose **Open exchange folder** and import that whole folder into [Karting 7](KARTING_7.md). Keep the surrounding run and originals for troubleshooting.

### Read the quality screen

![Synthetic left leg with a held-out LED check, reported losses and two motion traces](images/desktop/quality.png)

In this camera example, the middle marker checks the clock independently. Read the estimated uncertainty alongside the residual. A small residual alone cannot remove frame timing uncertainty. The motion traces use elapsed time from the first committed sample. Blank intervals have no usable estimate.

### Choose the timing evidence

| Option | What to record |
| --- | --- |
| Local only | Use logger seconds for calibration. Leave timing blank for a bench recording. No shared comparison is available for this leg. |
| Observed times | Select the camera or RaceBox reference and give its exact ID. Enter first-lit times on that reference in seconds, their source and measured resolution. Fit the outside pulses and reserve an independent interior check. Leave unobserved rows blank. |
| Camera frames | Choose the original chapter and its verified frame-zero offset on the named camera timeline. Use **Find frame**, scrub to the pulse, step from dark to first lit and choose **Use frame**. Frame numbering starts at zero. Alternatively enable **Detect LED**, draw a rectangle with **Select LED on frame** and enter the visible IDs in order. Confirm decoded presentation times and detected frame numbers in quality review. |

**Add chapter** is for continuous splits with independently verified offsets. Separate camera stops and edits need separate treatment in Karting 7. Avoid fitting across them. When clock evidence fails, check the markers and offsets. Keep local motion with logger-second calibration if alignment cannot be recovered.

## Optional LVZ

Choose **LVZ tools** to open the existing Studio workflow in a separate window. Use **Open settings** to reopen an older session or **Load synthetic demo → Process and export LVZ**. Select **Single logger only** for one side without a camera. The camera-aligned LVZ demo has 14,157 valid samples for L and 14,078 for R. Its timeline differs from the standalone logger grid. [LVZ and Resolve instructions](LAPVIZ_AND_VIDEO.md)

## What carries over

| Saved locally under `measurement/user-data/` | Reuse |
| --- | --- |
| `outings/` | Dated exchange preparation settings with source fingerprints. Keep these private. |
| `sessions/` | **Save settings** in LVZ tools stores the existing camera and foot settings. |
| `profiles/` and `devices/` | LVZ tools register device configuration and calibration. Reuse orientation only for an unchanged mounting with fresh neutral evidence. |
| `exports/` | Each successful run gets a separate directory. Keep its `settings.json` and `quality.json` with the output. Reopen settings in the matching workflow. |

Missing a marker, leg, clip or RaceBox file? [Choose a recovery path](TROUBLESHOOTING.md).
