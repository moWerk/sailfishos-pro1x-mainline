# libcamera 0.8.0 for the Pro1-X (Release 15.qx1050)

The 0.7.2 series in `../libcamera/` rebased onto upstream v0.8.0, plus the zero-copy work of
2026-12-01. Runs on the author's phone since 2026-12-01, first with kernel k6 (linux-pro1x
`sfos-7.3-k6`), since 2026-12-02 with 7.4.0-rc5 (`sfos-7.4`). In the camera app since
2026-12-02 with QtMultimedia Release 21 (`../qtmultimedia/`, 0020 is needed for 0.8's
location names): starts on the main camera, switching to the front camera works.

Files: `0001-0037` (`git format-patch v0.8.0..`), `libcamera.spec` (Version 0.8.0, Release
9.qx1050, `-Dipas=softisp`), `imx582.yaml` and `s5k4h7.yaml` (installed to
`share/libcamera/ipa/softisp/`). Build as for 0.7.2 (`packages/libcamera-qx1050/README.md`):
patches applied in the tree, `mb2 -t <target> --snapshot=<new name> build`.

## What changed against the 0.7.2 series

- 26 of the 29 patches carried over. Upstream renamed `src/ipa/simple` to `src/ipa/softisp` and
  moved the exposure algorithm to libipa; the patches that keep exposure, colour and focus over
  a camera restart (0017) and raise VBLANK for long exposures (0018) were ported onto upstream's
  new AGC state.
- Dropped: 0012 (manual gain, exposure time and EV are upstream now; EV is now 2^EV over +-8,
  so the camera app's EV steps look stronger) and the exposure loop tuning 0020/0026 (that loop
  no longer runs). Exposure is tuned the upstream way in `imx582.yaml`:
  `relativeLuminanceTarget: 0.14` and an `AeExposureMode` that raises the exposure time to 33 ms
  (30 fps), then the gain to 4, then the exposure time to the 66 ms automatic cap, then the gain.
  Release 8 (2026-12-05): the first derived target, 0.2, overexposed in daylight (washed out
  photos, sky clipped); 0.14 was judged much better in the camera app, on both cameras. The
  33 ms step gives the same daylight brightness as exposure first up to 66 ms at 30 instead of
  20 fps. Not yet measured on the chart.
- The EGL leak fixes are upstream in 0.8.0. Autofocus for the software ISP is not, so the whole
  autofocus stack carries over unchanged.

## Zero-copy GPU import (0027-0030, 2026-12-01)

The GPU debayer copied every frame because the raw buffer could not be imported into EGL: the
CAMSS RDI output ignores the requested line stride (frame mode, 5000 bytes for 4000 pixels).

- 0028: on Qualcomm CAMSS, search the VFE PIX path first; it is line based and honours the
  stride. The RDI paths stay the fallback.
- 0029: ask for a stride that is a multiple of both 64 bytes (EGL pitch) and the 5-byte group of
  packed RAW10; CAMSS rounds anything else up to a whole group (4096 became 4100).
- 0030: the simple pipeline set the stride but left `planesCount` at 0, so the multi-planar
  video node never saw it. Upstream bug.
- 0027: the EGL debayer called `inMapped.value()` on a directly imported frame without a stats
  update, which aborts; it finishes the stats frame without a mapping instead.

With kernel k6 (the IMX582 now reports its CSI-2 pixel rate, so the PIX path also takes the
full 4000x3000 mode), measured headless on the phone: rear viewfinder 1440x1080 debayer
19.1 ms per frame instead of 26.0 (0.7.2 over RDI), front camera 18.4 ms, 12 MP frames from
`cam`, no import failure.

## 0031: frame duration of frames without statistics

The software ISP produces statistics on every fourth frame. libipa's AGC computed the frame
duration of the others from the minimum frame duration, so three frames in four reported
14.8 ms at a 66 ms exposure. Now the longer of the minimum and the frame's exposure time:
40 of 40 frames report 66 ms. Upstream bug.

## 0032: continuous focus in video (Release 9, 2026-12-05)

In video the focus was lost on a pan and not found again, and a video started blurred until a
high-contrast subject came along. Three changes in libipa's Af: after a loss, wait until the
sharpness is steady (two measurements within 10 %, at most about 1.5 s) before refocusing, since
a scan during a pan settles anywhere; accept a local refocus only if its peak is 15 % above the
window's first sample (a blurred scene is flat), otherwise scan the whole range; and check a focus
carried over a camera restart (photo to video) instead of taking its first frame as the
reference. Author's test in the camera app: focus found in every situation tried, near and far,
in video and photo, sometimes after about 2 s.

## Upstream candidates

0028 (PIX preference, as an option for CAMSS), 0029, 0030 and 0031 are general fixes; nothing
has been sent.

## 2026-12-24

- 0033-0035 (Releases 10-13, already on the phone): full scans start at a tuned lens position
  (`scanStart`), statistics every second frame below 7 MP, long lens moves ramp (`lensStepMax`).
- 0036 (tested on the phone, not yet in an rpm): continuous AF refocuses only on a still scene
  (`settleFrames`/`settleMax`/`settleTolerance`), focus is lost after `lostFrames` low measurements,
  a much sharper scene after a lock is checked (`sceneRise`), a scan that saw no subject parks the
  lens at `flatPosition` (`flatRatio`), one measurement is skipped after each scan step
  (`stepSettle`). All keys default to the old behaviour; imx582.yaml sets them. Measured on the
  chart rig: cold-start locks on the peak 9 of 9 (6 of 9 before), a simulated pan 7 refocuses
  instead of 15, no more lens stuck at the near end after a dark or white field.
- 0037 (Release 14, k8): sensor delays for the imx582 (exposure, gain, vblank, hblank 2 frames; libcamera
  used unverified defaults). 12 MP auto exposure settles in about 8-10 s after start instead of up to 18 s,
  no runaway in 8 of 9 starts on the chart rig. Release 14 = 0001-0037 with this imx582.yaml.
- Release 15 (k8): imx582.yaml gains lens shading correction (Lsc, polynomial form so cropped video
  modes are right) from the stock LSC tables of com.qti.tuned.lce_imx582.bin (the file the Ccm comes
  from too), mirror-averaged, gains capped at 3.95 with colour kept; corners ~0.5 -> ~0.85 of the
  centre, cyan corners gone. Colour retune on top: the soft ISP's AWB and AGC see the statistics before
  lens shading, so the Ccm compensates the grey-world bias per colour temperature (diag kr,1,kb), a
  half-strength chart correction at 5150/6350 K, all matrices x1.151 (clipped whites stay white) and
  relativeLuminanceTarget 0.104 with an AeConstraintMode lower bound (subject level as before). Grey
  patches neutral, ColorChecker dE 4.2 -> 3.2 (1080p), 5.4 -> 3.1 (12 MP). Tuning tools and numbers:
  the camera session report of 2026-12-24.
- 0038/0039 (k9 candidate, on the developers' phone as 0.8.0-18): CAMSS gives no frame-start event, so the
  simple pipeline paired each frame's statistics with the sensor controls of the wrong request; with the soft
  ISP lagging the sensor at 12 MP (about 13 of 24 fps processed) the AGC saw dark frames as long exposures and
  ran away to a white image for seconds. 0038 pairs statistics with the sensor writes by capture time and sends
  the newest AGC values; 0039 adds optional AGC keys (startupFrames, maxDigitalGain, clippedShare/clippedStep),
  all off by default. 12 MP startup in daylight: runaway 0 of 10 (10 of 10 before under load), settled in
  1.25-1.75 s instead of 2.5-6 s; 1080p unchanged. (coarseFullScan, 0.8.0-16, is NOT in this set: it
  focused on a close object at the frame edge in a garden scene.)
