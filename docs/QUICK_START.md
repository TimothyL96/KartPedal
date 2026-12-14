# 🚀 First export on Windows

[Install the prerequisites](#install-on-another-windows-pc) before first use. Existing installations should repeat the requirements command to update Pillow.

## First exchange

1. Open [Start KartPedal.cmd](../Start%20KartPedal.cmd). Choose **Try synthetic demo**. The two sides have different clocks and intentional dropouts.
2. Keep the supplied windows and select **Synchronize → Check quality**. Expect 14,228 valid left and 14,147 valid right rows on their local grids. Inspect the independent check for each leg. Neither ankle angle nor its rate measures pedal effort.
3. Choose **Export for Karting 7 → Open exchange folder**. Keep the entire directory with its manifest, intervals and side folders. Retain the surrounding run privately. [How to import](KARTING_7.md#review-and-import)
4. For real data select **Open outing** and follow the [desktop guide](USER_GUIDE.md#at-the-laptop). A bench recording without calibration can still be scanned. To run without a window use the [outing CLI](KARTING_7.md#what-the-processing-agent-does).

### What to keep

A desktop exchange run appears under `measurement/user-data/exports/<run>/`.

```text
<run>/
  settings.json       Reopen the reviewed settings
  quality.json        Inspect integrity, coverage and warnings
  exchange/           Select this entire folder in Karting 7
    manifest.json     Reference, sides, units and checksums
    intervals.csv     Supported joint candidates, if any
    L/                Left measurements and clock evidence, if recorded
    R/                Right measurements and clock evidence, if recorded
```

This is a partial listing. Keep the whole run and the original recordings. Use [Ankle timing](KARTING_7.md#select-ankle-timing) to select the correct reference. The [full file contract](ARCHITECTURE.md#standalone-exchange-v1) describes each table.

## Optional LVZ example

**Double-click [Start KartPedal.cmd](../Start%20KartPedal.cmd).** Choose **LVZ tools**. The launcher selects the project’s Python environment. The demo already includes both SD trees, a camera clip, a RaceBox-format file and filmed marker locations.

1. Under **Inputs**, click **Load synthetic demo**. The video and CSV paths appear. Leave the supplied calibration and marker settings in place.
2. Click **Process and export LVZ**. Follow the progress on **Quality**. The first run can take longer while Python compiles the estimator.
3. Look for **LVZ ready** and select **Show finished export folder**. Expect 14,157 valid left and 14,078 valid right samples out of 14,400 rows in this fixture. Its intentional gap tests how missing data travels through the workflow.
4. Open **KartPedal.lvz** using **Open a file** in [LapViz Studio](https://lapviz.studio/). For the video result, [play the prepared edit](../measurement/artifacts/final/review.mp4). To make a strip from a new export, follow [LapViz and video](LAPVIZ_AND_VIDEO.md).

![Actual Inputs tab with the supplied recording loaded](images/lvz/desktop-inputs.jpg)

For a first bench recording, select **Single logger only**, choose one SD folder and enter calibration intervals in **Logger seconds**. The LVZ uses that foot’s own clock. **Camera-aligned** adds the clip and marker controls for synchronized playback. Switching timelines keeps your camera entries in the open form.

## Files in an LVZ run

| File in the new export | What to open it for |
|---|---|
| `KartPedal.lvz` | The original native-rate session for Studio |
| `quality.json` | Input fingerprints, integrity, sensor clocks, marker fits and quality counts |
| `L-events.json`, `R-events.json` | Event crossing time and time confirmed |
| `L-profile.json`, `R-profile.json` | Device, neutral calibration, sensor axes and biases |
| `settings.json`, `source-frames.csv` | Reopen the run settings and look up elapsed source frame times |
| `L-motion.f32`, `R-motion.f32` | Estimated angle, rate and validity reason used by the video and LVZ writers |

Only recorded sides get side files. The app saves each export under `measurement/user-data/exports/<run>/`. The separately rendered demonstration and its cut map are in the [prepared media folder](../measurement/artifacts/final/).

## Install on another Windows PC

For a GitHub checkout, use Git for Windows with Git LFS and run `git lfs pull` from the project root. The full-length transparent demonstration is stored in LFS. The LVZ and short review MP4 are regular repository files.

If Git reports **“Clone succeeded, but checkout failed”** with an active `post-checkout` hook, leave clone protection enabled. In the untouched new clone, run `git status --short`. If clean and files are present, continue with `git lfs pull`. Inspect the hook and verify it belongs to Git LFS. If tracked files are missing, restore only in a fresh clone with no local edits.

~~~powershell
git restore --source=HEAD --staged --worktree -- .
git lfs pull
~~~

Keep the project folders together. Use 64-bit Python 3.12 with Tcl/Tk and Node.js on PATH. The release was exercised with Python 3.12.7 and Node 24.24.0. Python supplies the desktop and estimator. Node verifies the binary journal. The Python requirements include the FFmpeg used for video. [Python for Windows](https://www.python.org/downloads/windows/) · [Node.js](https://nodejs.org/en/download)

From PowerShell in the KartPedal folder, run once on a new installation (package downloads require internet).

~~~powershell
python --version
node --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r measurement\requirements.txt
.\.venv\Scripts\python.exe -B -c "import tkinter,numpy,scipy,numba,PIL,cv2,imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_version())"
~~~

For an offline installation, on a connected Windows machine with the same Python version and architecture, download the wheel set once. Keep it outside the checkout.

~~~powershell
python -m pip download --only-binary=:all: -r measurement/requirements.txt -d ../kartpedal-wheels
~~~

Copy that directory alongside the offline checkout. With Python, Tcl/Tk and Node already installed, create the environment as above and replace the install command with the following.

~~~powershell
.\.venv\Scripts\python.exe -m pip install --no-index --find-links ../kartpedal-wheels -r measurement/requirements.txt
.\.venv\Scripts\python.exe -m pip check
~~~

Launch the app again. [If startup fails](TROUBLESHOOTING.md)

## Optional terminal equivalent

Run this from the project root. Choose a fresh destination under KartPedal for every run. The example generates a unique folder, which you can also use as the input for rendering a strip.

~~~powershell
$run = "measurement/user-data/exports/demo-$(Get-Date -Format yyyyMMdd-HHmmss-fff)"
.\.venv\Scripts\python.exe -B measurement/pipeline.py measurement/artifacts/outing/job.json $run
~~~

[Back to KartPedal](../README.md)
