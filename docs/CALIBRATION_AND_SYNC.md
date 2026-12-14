# Calibration and synchronization

**Calibration** establishes what a positive ankle movement means for one physical mounting. **Synchronization** establishes when that movement appears in one video. A clean angle trace can still be paired with the wrong frame. Check both before comparing feet or laps.

## Calibrate one side

1. **Start DJI and identify the foot.** Film a stationary side view of shoe and shin, heel supported, toes up in neutral. Hold still for several seconds. The estimator needs at least 100 valid 100 Hz samples from each IMU.
2. Keeping the ankle angle fixed, **rock shoe and shin together** about a fixed ankle pivot in the forward/back plane. Include several smooth reversals. Note one portion moving toward the press direction. This identifies the hinge axis and its sign. The rocking interval needs ≥100 valid samples and the positive portion ≥8.
3. Perform separate, visible ankle presses and returns. Confirm positive excursion in the expected direction. Watch for pod rocking, suit motion or the lace capsule twisting. A positive calibration fit alone cannot establish a mechanically stable mount.
4. For each leg, enter each start and end in its labelled pair. Choose **Video seconds** for seconds on the selected camera reference or **Logger seconds** for MCU seconds. In the supplied right logger, neutral runs from 1.800 to 5.000 s, common rocking from 5.550 to 11.201 s, and its positive segment from 5.550 to 5.820 s.
5. On the same device and confirmed identical mounting, select a saved profile and enter a **fresh 1–60 s neutral interval**. Device, side, configuration and neutral orientation must agree. For v1 reuse, assign a mount ID at full calibration and supply that ID again with the profile. Repeat full calibration for legacy profiles without mount identity. Remove the saved profile and perform full calibration after a refit, changed sign or failed neutral check.

![Left leg calibration with gyro traces and the three highlighted intervals](images/desktop/calibration.png)

The screenshot uses the synthetic **left** leg. The times in step 4 belong to the **right** leg. Each logger has its own origin. Use the observed windows for that leg. [Optional LVZ controls](images/lvz/desktop-calibration.jpg)

![Measured neutral gyro noise from the synthetic right sensors, and timing residual versus uncertainty](images/plots/calibration-and-time.png)

**Reading the example.** The right shoe’s neutral gyro noise was 0.188°/s at the 95th percentile, the shin’s 0.151°/s. Both pivot fits were accepted. The fresh-calibration stillness test rejects noise above 2°/s or mean gravity magnitude more than 0.08 g from 1 g. A rejected interval calls for checking the video, sensor identity and mount. [Right calibration profile](../measurement/artifacts/final/R-profile.json)

## Match each independent clock

Use one uninterrupted calibration sequence. Missing, clipped or uncertain samples invalidate the fit. A mean gyro magnitude above 5 degrees/s also fails the neutral check. For bench work choose **Local only** and logger seconds. For alignment film the first marker before calibration and the last after driving. Select the exact shared reference ID and clock. Review each leg separately. A boot restart always needs a new fit.

| Exchange option | Evidence and recovery |
|---|---|
| **Observed times** | Enter logged IDs, first-lit reference seconds, fit/check roles, source and observation resolution. RaceBox needs independent observations in elapsed seconds from its first record. Camera times cannot be used directly on that clock. |
| **Camera frames** | Choose original continuous chapters and each verified frame-zero offset in camera reference seconds, normally 0 for the first. Enter distinct zero-based first-lit frames with a preceding dark frame. Automatic roles fit outer pulses and check interior ones. |
| **Detect LED** | Select the LED on a frame and list each chapter's visible IDs in order. Review the first-lit frames, presentation times and residuals. On an extra or missed pulse inspect the rectangle or enter manual frames. |
| **Video seconds** | Keep calibration inside the checked camera fit. Calibration evidence retains the original observations and reference ID. Conversion to MCU seconds happens once. A failed fit blocks video calibration. Supply independently observed logger windows for local motion. |

The exporter reads original frame ticks and time base. The longest preceding frame interval at the selected rises sets the resolution. Verify continuity independently. Adjacent chapter offsets must match the preceding last frame plus nominal frame period within 1 ms. Never bridge stops, timestamp discontinuities or edits with guessed offsets. Use one continuous reference per exchange and handle edit spans in [Karting 7](KARTING_7.md#job-fields-and-clock-boundaries).

![Camera frame setup for the left logger with the synthetic LED and three pulse IDs](images/desktop/camera.png)

**Worked example.** In the synthetic demo, set **Clock** to **camera** and choose **Camera frames** on the left. Choose the supplied clip, leave the offset at zero and enable **Detect LED**. The example rectangle is `26,23,14,14` in source pixels. Enter `start,check,end` in observed order. The three rises appear at frames 6, 3677 and 7145. The middle observation at 73.54 s checks the fit independently. On real footage select the filmed LED and use the actual logged IDs.

**Check quality** reports timing per side. Exchange uncertainty includes observation resolution, maximum marker residual, worst sensor uncertainty and 5 ms for grid sampling. Require a total within 50 ms and inspect the first, independent middle and final cues visually. A fit remains an estimate pending FIFO hardware validation. Without a fit only local motion is available.

Action candidates require a secure mount, confirmed positive direction, at least three controlled cycles and an evidence note. Restrict the action interval to elapsed logger seconds from the first committed sample, after calibration. Only supported crossings and confirmations get candidate labels. Ankle motion cannot establish contact, pedal position or applied force.

| Clock | What you do | What to inspect |
|---|---|---|
| Shoe/shin → their logger | Automatic from FIFO sensor ticks, read brackets and reset epochs | `sensor_clocks` lists anchor count, µs per tick and maximum fit residual per sensor/epoch. |
| Each logger → DJI clip | Film three complete short BOOT pulses while stationary. Use start/end for the fit and reserve a middle pulse as an independent check. | First lit frame in **elapsed clip seconds**. Check residual, frame period, uncertainty and supported time range. |
| RaceBox → DJI clip | Match at least three **independently** identifiable crossings or verified common-time events spanning the clip. Use two to fit and one inside them to check. | GPS elapsed seconds from the first CSV record, video elapsed seconds and role. Check track direction and lap numbers. |

**Automatic LED detection.** Choose **Select LED on frame**, scrub to a lit frame and drag tightly around that side’s LED. Supply the filmed IDs in observed order. The detector needs darkness before and after a roughly 700 ms pulse. Avoid a whole-frame brightness change in the rectangle.

**Manual correction.** Clear the automatic pulse option. Enter the actual logged ID, first-lit elapsed frame time and role on each line. The synthetic right recording uses these literal IDs and times. Real firmware records numbered marker IDs.

~~~text
start, 0.28, fit
check, 73.74, check
end, 143.10, fit
~~~

For the original LVZ demo, the held-out right marker agreed to about **0.00015 ms**. The camera has **20 ms** frames, and the combined estimated timing uncertainty was **20.06 ms**. The Quality table shows 20.1 ms uncertainty. The processing log shows a marker residual below 0.01 ms. A residual above **50 ms**, a missing check or a check outside the anchors prevents an accepted camera fit. Each source clip needs its own timing evidence. [Full clock values](../measurement/artifacts/final/quality.json)

**Optional LVZ RaceBox import.** Request extended custom CSV with timezone-qualified UTC time, GPS position, speed and lap counter. Select the speed unit actually exported. **Inspect GPS lap crossings** lists candidate times, which still need an identifiable match on video. Leave anchor pairs empty to validate the CSV separately and export foot data without synchronized speed or laps. Ankle onset and GPS deceleration are different physical events.

## Reproduce the camera check without hardware

Run from the project root after [installation](QUICK_START.md). This synthetic right-leg example uses the original demo clip.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
$work = "measurement/user-data/clock-$(Get-Date -Format yyyyMMdd-HHmmss-fff)"
& $python -B measurement/outing_cli.py prepare measurement/artifacts/outing "$work/review.json" --right R --reference camera demo-source --windows R video 0.4 3.6 4.15 9.8 4.15 4.42 --chapter R synthetic-camera.mp4 0 --detect R 1 66 23 14 14 "start,check,end"
& $python -B measurement/outing_cli.py export "$work/review.json" "$work/run"
~~~

To repeat manually, start a fresh run and replace the detection option with these frame observations.

~~~text
--frame R 1 start 14 fit --frame R 1 check 3687 check --frame R 1 end 7155 fit
~~~

[Clock regression tests](../measurement/test_synchronization.py) compare motion and event files byte for byte, reopen video settings, exercise a split at 70 s and reject a 1 s camera stop. They also simulate variable frame intervals, failed independent checks and changed mounts.

## Physical acceptance after delivery

Film ≥20 press/return cycles per side. Score event crossings against visible motion with frame uncertainty. V18 targets ≥95% detection, p95 timing error ≤50 ms where measurable, and angle error and drift <10% of usable range. On a rigid object, shared rotations should produce no confident relative events. Repeat with fixed-pose effort changes, bracing and cable flex, then remove and refit ×3. Inspect video for slip or false motion. [Synthetic results and open physical gates](TEST_RESULTS.md)
