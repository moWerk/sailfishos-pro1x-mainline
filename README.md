# SailfishOS on the F(x)tec Pro1-X with a mainline kernel (bring-up prototype)

SailfishOS 5.2.0.22 (aarch64, Jolla's repositories) running on the F(x)tec Pro1-X
(qx1050, Qualcomm SM6115) on its own mainline kernel (7.4.0-rc5-qx1050: Linux 7.4-rc5 plus
the Pro1-X series, published as [linux-pro1x](https://github.com/moWerk/linux-pro1x); started
from the sm6115-mainline tree at 7.1), without libhybris or any Android pieces. The work
builds on nyymi609's NixOS port of the device (fxtec-pro1x-nixos: kernel patches, firmware
set, UCM audio profile, U-Boot) and borrows its userspace shape from the PinePhone port
(sailfish-on-dontbeevil). Since 2026-11-24 it is packaged in the five-repository layout of
the mainline HADK.

This is a prototype made with LLM assistance (Claude, driven and reviewed by moWerk) since
October 2026. It is meant to be read and rewritten by someone with porting and upstreaming
experience, not merged as is. Every decision that was taken is written down here or in
`notes/`; where something was guessed, the file says so.

Joining the port with a coding agent, or reviewing it: start with [AGENTS.md](AGENTS.md)
(repositories, install layouts, safety rules, triage, crash logs, build and install).

## State (updated 2026-12-03)

**What changed since 2026-11-11**, newest first; tested on the device by the author unless
marked otherwise:

- 2026-12-08/09: kernel **7.4.0 Release 0.5.rc5, built with clang/LLVM and Rust** on the build host
  (kernel-adaptation-qx1050 `k7.4`: `build-kernel-host.sh` stages the kernel in `linux-prebuilt/`, the SDK only
  packages it): the **Rust binder** with binderfs (Linux 7.4 dropped the C binder) and **SquashFS LZ4/XZ/ZSTD**
  meant for AppSupport and Waydroid. On 0.5.rc5 every binder mmap failed with EINVAL: with
  CONFIG_SCHEDSTATS off, bindgen dropped the alignment of the empty `struct sched_statistics`, so the Rust view
  of `task_struct` was 40 bytes off and the binder compared the wrong `mm`. **Fixed in 0.6.rc5 (2026-12-09):**
  SCHEDSTATS on, and the host build now compares every Rust binding's size and alignment with C
  (`check-rust-layout.py`). **Waydroid works** on the author's phone: Waydroid 1.4.3 from Chum (LineageOS 20),
  Firefox 162 installed and running; the dnsmasq package it pulls in enables a system dnsmasq that takes port 53,
  disable it (`systemctl disable --now dnsmasq`). **Headset**: the button works (droid.qmap keymap for lipstick's evdev keyboard),
  a headset plugged in while the speaker plays is taken over at once (wcd937x registered a GND/MIC swap without
  a switch; the speaker amplifiers' bias read as a cross connection). **Portrait phone videos** play upright
  and smooth (QtMultimedia 24 turns them on the GPU; before, a CPU rotation of every frame made them drop to a
  few fps after minutes). Wake flash rarer (panel starts at brightness 1), not gone. Boot splash says 7.4.
  USB developer address 192.168.215.16. Bundles **pro1x-k5** (packaged state), **k6** (k5 corrected), **k7**.
- 2026-12-02: kernel **7.4.0-rc5-qx1050** on the author's phone (linux-pro1x `sfos-7.4`: the
  series rebased onto v7.4-rc5, 58 commits clean, 7 adapted, 8 dropped as upstream or no longer needed): no failed
  units, modem, IMS, Wi-Fi and USB up, a call on a wired headset and playback after it. Audio:
  the wcd937x headphone PA switching (the pop fix) is now idempotent; 7.4 mutes a stream more
  than once, which drove the class-H counts below zero and left every output silent after a
  call until a reboot (also backported to `sfos-7.3` and `sfos-7.3-k6`, not run there). The
  **camera app works with libcamera 0.8** (QtMultimedia Release 21: Jolla's reopen fix, one
  lens click, and 0020 for libcamera 0.8's "Front"/"Back" location names): starts on the main
  camera, switching to the front camera works. **Wi-Fi power save off while the display is
  on** (router round trip 18 -> 2 ms). Virtual keyboard: the template's portrait screen
  rotation default is kept, only its lock removed; without it the keyboard covered half the
  screen with a black bar (found by Arseniy Movshev / dodoradio). The UFS clock-scaling
  deadlock (a hung-task panic, fixed upstream in 7.3.6 and 7.4) is the probable cause of the
  random freezes on the 7.3.0 based kernels (one confirmed by a panic log). Kernel bundle
  **pro1x-k4-2026-12-02** published (replaces k3).
- 2026-12-01: ofono Release 4 (upstream qmimodem fixes: SMS ack and UIM storage, RAT
  detection, SIM PIN functions, radio settings): modem and IMS healthy after the install;
  SMS and the PIN functions untested. QtMultimedia 0019 (Jolla's camera reopen fix) built,
  not yet installed. Kernel **k6** and libcamera **0.8** booted on the author's phone: clean
  health check; both cameras stream over the CAMSS PIX path with zero-copy GPU import, also at
  the full 12 MP (headless tests). Wi-Fi on 2.4 GHz HT20 at -41 dBm: about 54 Mbit/s both
  ways, that link's ceiling; power save costs about 16 ms per round trip.
- 2026-11-30: kernel **7.3.6-qx1050** (k5): v7.3.6 merged plus fixes from 7.4 (see Kernel);
  clean health check, Bluetooth on and off, no clicks. Camera: the hybris template's
  `60-multimedia.conf` removed (smoother viewfinder, video 25-30 fps instead of about 15,
  Gallery video thumbnails at once); libcamera 0.7.2-31 with three autofocus fixes. ofono
  Releases 2 and 3 (upstream security fixes; Michał Szczepaniak's "registered LTE modem
  counts as attached", which keeps VoLTE through an ofono restart and a GSM/LTE change).
  **No headphone pop** at stream start and stop (wcd937x). Internet radio no longer stutters
  (QtMultimedia 0018, Jolla's playbin3 change). Kernel bundle pro1x-k3-2026-11-30.
- 2026-11-29: **headset microphone** in apps and in calls. Kernel bundles pro1x-k2-2026-11-29
  and pro1x-nfc-2026-11-29 published as prereleases, first used on a second Pro1-X.
- 2026-11-27: kernel k2: thermal throttling (CPU cooling maps), the PMIC RTC built in (right
  clock from the first kernel line), `audit=0`. Vibration fixed (an effect missing from
  ngfd's list jammed it), MTP file transfer, the boot no longer waits for Wi-Fi. NFC: no more
  polling tick on headphones.
- 2026-11-26: **NFC** through nfcd and the port's NXP I2C plugin.
- 2026-11-24: the phone runs an image built from the five HADK repositories.
- 2026-11-23: smooth scrolling (tiled GPU rendering in the compositor, a CPU latency vote while
  the display is on); any key of the slide keyboard wakes the display, keyboard backlight with
  auto brightness on, a keyboard suspend race fixed; rear camera tuned on a test chart, shutter
  sound, photo viewfinder from the binned sensor mode.
- 2026-11-19: a flashable LVM image built by this repo's scripts, first installed on a second
  Pro1-X; cameras that miss their probe are retried from a timer; an ANSI keyboard layout.
- 2026-11-16/17: kernel panic logs survive a reboot; Bluetooth call audio built (untested).
- 2026-11-13/15: VoLTE plumbing (oFono 0022, `qx1050-imsd`), enabled at boot.


| Area | State | Where |
|---|---|---|
| OS | SailfishOS 5.2.0.22, upgraded in place from 5.1.0.11 on the bring-up layout; since 2026-11-24 the author's phone runs an image built from the five HADK repositories (package list in droid-config-qx1050's patterns). Jolla Store, OS update page, accounts and sync from `patterns-sailfish-consumer-generic` | `notes/sfos-5.2-upgrade.md`, droid-config-qx1050 `patterns/` |
| Kernel | **7.4.0-rc5-qx1050 since 2026-12-02** (linux-pro1x branch `sfos-7.4`: the series rebased onto v7.4-rc5, 58 commits clean, 7 adapted, 8 dropped because they are upstream in 7.4 or no longer needed; packaged by kernel-adaptation-qx1050 branch `k7.4`, since Release 0.5.rc5 (2026-12-08) built with clang/LLVM and Rust on the build host for the Rust binder). No failed units, modem, IMS, Wi-Fi, USB and the speaker up, the video codec on venus, CPU idle states counting on both clusters without the port's late initcall, a headset call and playback after it. The defconfig is the 7.3 one with `VIDEO_QCOM_IRIS` off (7.4's iris driver claims `qcom,qcm2290-venus`); the C binder driver is gone in 7.4, nothing on the image uses it. 7.4 is a release candidate. Before it: **7.3.6-qx1050**, k5 since 2026-11-30, k6 since 2026-12-01 (the 4000x3000 mode streams over the PIX path, which failed with "Pixel clock is too high for VFE" before). The 7.3.0 based kernels (k2, k3) carry a UFS deadlock between clock scaling and device commands (a hung-task panic and a reboot; one freeze on the author's phone confirmed from its panic log), fixed upstream in 7.3.6 and 7.4: the probable cause of their random freezes. Linux 7.3 plus the Pro1-X series in linux-pro1x, one commit per feature (branch `sfos-7.3`, 60 commits, fingerprint fixes included). `sfos-7.3-k5` merges v7.3.6 and adds fixes from 7.4 (GPU devfreq idle timestamp, msm scheduler priority inversion, q6asm positions reset at prepare, q6dsp-lpass-clocks driver data), WCN3950 debug logging off, wcd937x SoundWire port switches per channel, and the Wi-Fi `firmware-name` qrb4210 (board firmware with single-chan-info-per-channel); it keeps the port's own qrtr HELLO fix and reverts upstream's variant until a series of cold boots is tested. `sfos-7.3-k6` adds the IMX582 CSI-2 pixel rate, the MDSS AHB clock, QUSB2 tuning, the DSI wait skip and CCI SCL clock stretching. The headphone PA fix of 2026-12-02 (see Audio) is on `sfos-7.4`, `sfos-7.3` and `sfos-7.3-k6`. Packaged by kernel-adaptation-qx1050 (branch `main` = Release 4, `k5` = Release 5, `k6` = Release 6, `k7.4` = 7.4.0 Release 0.2.rc5) with the full `sfos-qx1050_defconfig`. The exported series `kernel/patches-7.3/` (with the upstream status of each patch in `kernel/HANDOVER.md`) stops at 0081 | linux-pro1x, kernel-adaptation-qx1050, `kernel/HANDOVER.md` |
| Packaging, install | three install layouts (AGENTS.md section 1): **the HADK image** from the five repositories (kernel-adaptation-qx1050, droid-hal-img-boot-qx1050, droid-config-qx1050, droid-hal-version-qx1050 and a firmware package), the author's phone since 2026-11-24; **the LVM image** built by this repo's scripts (`scripts/image-rootfs.sh`, `make-flashable-image.sh`, `flash-pro1x-sfos.sh`: volume group `sailfish` with root and home on userdata, `initramfs/init-lvm` with a rescue boot), since 2026-11-19 on a second Pro1-X; the NixOS dual boot of the bring-up (historical). The firmware package is not public: much of the firmware is signed for this phone and comes from its own partitions | AGENTS.md, `notes/flashable-images.md` |
| Kernel updates | **bundles for in-place updates** of the LVM image, published as prereleases: pro1x-k2-2026-11-29, pro1x-nfc-2026-11-29 (add-on), pro1x-k3-2026-11-30, pro1x-k4-2026-12-02 (kernel 7.4.0-rc5, QtMultimedia 21), pro1x-k5-2026-12-04 (the LVM image onto the packaged adaptation; stopped on a dependency, use k6), **pro1x-k6-2026-12-06** (k5 corrected), **pro1x-k7-2026-12-08** (on top of k6: the clang/Rust kernel 0.5.rc5, droid-config 202612072212, QtMultimedia 24, the 7.4 splash in the kd6 ramdisk); published bundles are never changed afterwards, fixes go into the next number; each with install, check and rollback scripts and checksums. k2 and k3 were first used on a second Pro1-X (dodoradio's); k4's kernel and QtMultimedia run on the author's phone, the bundle itself not yet installed in this form. The HADK image takes the kernel-adaptation and img-boot RPMs in one transaction, then a verified write to `boot_<slot>` | AGENTS.md section 5 |
| Mobile data | works, toggle in Settings works: ofono patch 0020 (DPM open port, QMAPv4 with DL aggregation, bind without client type), rmnet links with MAPv4 checksum offload. Data after a GSM/LTE change with Release 3 or 4 not yet tested | `patches/ofono/`, `sparse/usr/bin/droid/qx1050-modem-prep.sh` |
| Calls, SMS | calls connect both ways, ringtone plays, SMS; Settings > SIM cards (`jolla-settings-networking-multisim`). ofono Release 4 adds the SMS ack with UIM storage and the SIM PIN lock and change functions: untested. Jolla's emergency location plugin does not load (it needs more of Jolla's ofono API than 2.12 has) | `patches/ofono/README.md` |
| VoLTE | **prototype, enabled at boot**: incoming calls over VoLTE worked on 2026-11-12 (Vodafone DE, LTE: two calls rang at once, the status bar stayed on 4G, audio both ways). oFono patch 0022 (the modem's profile index for the IMS APN, plus an IPv6 fix) and the daemon `qx1050-imsd` bring the IMS connection up through oFono when the modem asks. Since ofono Release 3 the IMS connection comes back after an ofono restart and after a GSM/LTE change (2026-12-01: back within about 1.5 min; the first attempt after an ofono restart fails and imsd retries). Calls through the daemon, outgoing calls and suspend untested | `notes/volte.md`, `patches/ofono/`, `tools/volte/` |
| Crash evidence | **panic log survives a reboot** (2026-11-16): ramoops at 0xffc00000 (kernel patch 0075, pstore in the config); `qx1050-pstore-save` copies it to `/var/log/pstore/<time>/` at the next boot. The lockup and hung-task detectors plus `/etc/sysctl.d/90-qx1050-panic.conf` turn a silent hang (a task blocked over 120 s, a soft or hard lockup) into a panic and a reboot 10 s later. Tested with a sysrq crash: kernel log with call trace, console and a userspace marker kept. A long press reset cuts the memory's power and loses the log: let a hung phone reboot itself. Not covered: a task that oopsed and hangs while exiting (the hung-task detector skips exiting tasks; seen 2026-11-17), and a hang without a blocked task. The saver keeps a record only when the previous boot left a crash log | `kernel/patches-7.3/0075-*`, AGENTS.md section 4 |
| Call audio | **works** both ways on the earpiece and the speaker, switching between them takes about 2 s, volume keys set the call volume (2026-10-29). **Wired headset in calls** (2026-11-29, a call to a landline: the other end heard the headset mic): `pro1x-voice-call` 0.1-11 takes the headset mic when the card is in a Headset call profile, and since 0.1-10 it starts only when ofono reports a call. The codec DMA back ends stall on every start in the call profile; the helper restarts them. Bluetooth headsets in calls: built (2026-11-17), not yet tested in a call: oFono's handsfree audio manager gives the earbuds an HFP profile, the policy uses oFono's profile names, kernel patches 0076/0077 route the DSP voice session to the AFE real-time proxy ports, and the helper bridges them to the headset with two PulseAudio loopbacks. Open: an echo canceller, the earpiece mode switch (`RX_EAR Mode`) to compare in a call | `packages/qx1050-voicecall/README.md` |
| Sensors | **working** from boot: accelerometer, magnetometer/compass, light, proximity (gyroscope adaptor built, untested) and the step counter (the Sensor Core's pedometer: 181 steps counted for 170 walked; logged per day by sensorlogd, the AsteroidOS step logger by dodoradio; the Steps app's own top-menu toggle, with `95-qx1050-steps.conf` putting the SSC adaptor back after the app's hybris setting) through the ADSP Sensor Core (hexagonrpcd + libssc + our sensorfw adaptors). Auto-rotation, tilt in apps, auto brightness, proximity in mce. libssc patched so a missing sensor service no longer blocks sensorfwd (lipstick 25 s -> 7 s) | `packages/sensorfw-qt5-ssc/`, `packages/sensorlogd/`, `notes/sensors-design.md` |
| Charging | Settings > Battery charge limit: mce switches the PMI632 charge enable through a new `charging_enabled` attribute (kernel patch 0017); stops at the set limit and **holds its reading** since 0068 (2026-11-09: 80 % held at 0 mA while the voltage relaxed; before, the gauge re-anchored on the raised voltage and read 98 %). Plug-in shows the charging notification with its sound, then the USB mode notification; unplug is silent (kernel patch 0025, usb-moded cable delay 500 ms). Low battery warning works. While charging on a DCP charger the phone stays awake until the limit or termination (0040); on a host port it stays awake so ssh keeps working (0048); a host misread as DCP after a sleep gets one more detection (0052); a cable plugged into a sleeping phone wakes it within 2 s (0046, 0047). Battery estimate from the PMIC ADC (`pro1x-adc-battery`, out of tree): no OCV anchoring right after a charger (0036), the sleep OCV as anchor (0044). 5 V only, input limited to 1.5 A. No fast charging, on purpose: the stock Android only fast-charged with F(x)tec's own charger, and the six-year-old cells are better kept on slow charging | `sparse/etc/mce/92-qx1050-charging.ini`, `sparse/var/lib/environment/usb-moded/`, kernel 0017, 0025, 0036, 0040, 0044, 0046-0048, 0052, 0068 |
| Thermal | **CPU cooling maps** since k2 (2026-11-27): the CPUs are throttled at the passive trip points of the SoC's thermal zones (cooling devices for both clusters registered); throttling under load not yet measured. The PMIC temperature alarm threshold fix came with v7.3.6 | linux-pro1x `d6220747a` |
| Display | panel turns off with a clean fade: the panel driver now sends display off while video still runs (kernel patch 0023); before, every blank ended in one corrupted full-brightness frame. Wake: the panel came out of sleep at its power-on brightness before the backlight was enabled (bright, dim, then the ramp); kernel patch 0030 sends the level before display on: one unclean ramp seen in about 12 wakes since, not reproducible. No brightness writes while the DSI host is off (0042: the `-22` errors at every blank are gone). The panel's enable GPIO follows the panel (0053), which had stayed high through sleep. k6 adds the MDSS AHB clock and the DSI wait skip (faster brightness fades expected; under test) | kernel 0023, 0030, 0042, 0053 |
| Double-tap to wake | **works**: double-tap the dark screen to wake it, as on Jolla's own devices (many community ports lack it). mce's doubletap module with the touchscreen driver's wakeup gesture | `sparse/etc/mce/` |
| Sleep | **suspends** (s2idle) and reaches RPM **vmin** since 2026-11-02: PM_AUTOSLEEP (the kernel had none, so mce could never suspend), the TB-J606L fastrpc and SMP2P fixes (0032-0034, the ADSP sensor process crashed at every resume before), the cluster idle-state parameters the PSCI firmware had refused (0045: 96 % frozen instead of 50 %, no RCU stalls), the panel enable GPIO switched with the panel (0053: 73-79 to 49 mA), the q6afe LPASS vote handle (0054: the ADSP sleeps for the first time), the UFS lane clock backport and UFS power-down in system suspend (0055, 0056), dispcc on the active-only XO (0057), a system power domain under the MPM (0049-0051) and the modem edge as a wakeup source (0058-0060: SMS and calls arrive at once while asleep). Measured by the PMIC fuel gauge: 35-40 mA asleep on battery over hours, vmin about 85-95 % of the time (was about 100 mA). Wakes: power key, keyboard slide, any keyboard key, double-tap (0035), RTC alarms, USB-C plug-in (0046, 0047), the modem. Left: the floor varies 29-32 vs 34-38 mA between boots, cause unknown; RTC alarms from dsme's iphb clients about every 6 min; the BT UART and IPA wakeups are turned off by udev rules (unmeasured); the Wi-Fi reconnect race, see Wi-Fi. Overnight 2026-11-10/11: 12 % in about 7 h asleep on the 4.5-year-old battery, Wi-Fi up, SIM in, fingerprint daemon running (author). Figures from the 7.3.0 kernels, not yet re-measured on 7.3.6 or 7.4 | `notes/sleep.md` |
| Touch | works, multitouch | kernel |
| Wi-Fi | ath10k (WCN3950, 1x1). Measured against a wired host (2026-10-30): 5 GHz VHT80 about 195 Mbit/s down, 210-225 Mbit/s up at -70 to -80 dBm; 2.4 GHz HT40 about 97 down, 80 up. connman, stable MAC derived from machine-id (connman is restarted once when wlan0 appears, on purpose: `notes/boot-audit.md`). Wake-on-WLAN (disconnect, magic packet) keeps the association through suspend (2026-10-30). The AP drops the sleeping station every 10-15 min and the reconnect raced the next suspend into a WLAN firmware assert that took the modem down (5 in 7 h); kernel patches 0061 and 0062 hold the system awake for the reconnect and hand a beacon miss to mac80211: 0 of 75 deauths raced and 0 asserts in 12 h (2026-11-06). Since 7.3.6-qx1050 the DT names the qrb4210 board firmware, whose metadata carries the channel info (the firmware reports single-chan-info-per-channel). **Power save off while the display is on** (2026-12-02, `qx1050-displayqos`; on again when the display goes off): the router round trip drops from about 18 to 2 ms. 2026-12-01 on 2.4 GHz HT20 at -41 dBm (an AP without HT40): about 54 Mbit/s down and 53 up, that link's ceiling; the October figures came from other AP setups. **Waydroid stopped Wi-Fi from reconnecting** (2026-12-13): connman adopted the container veth as Ethernet, which outranks Wi-Fi in the autoconnect, so after an AP deauth whose quick reconnect failed ("BSS entry in scan results is expired") the phone stayed offline for up to 2.5 days. A connman drop-in ignores veth and waydroid; with the veth down connman reconnected within a second | `sparse/lib/udev/rules.d/70-qx1050-wlan-mac.rules`, `70-qx1050-wowlan.rules`, `sparse/etc/connman/main.conf.d/50-qx1050-ignore-container-veth.conf`, kernel 0061, 0062, linux-pro1x `c0625fdbf`, droid-config-qx1050 `qx1050-displayqos` |
| Storage, memory | UFS reads at queue depth 1 nearly doubled (Benchymark storage 72/48 -> 76/86 MB/s write/read): the UFS PM QoS vote now follows the clocks (kernel patch 0024), so CPUs stay out of deep idle (666 us exit latency) while UFS is busy. zram swap: 3.5 GB lz4 (Jolla's `zram` package, CONFIG_ZRAM=m) (2026-10-29) | `kernel/patches-7.3/0024-*`, `kernel/sfos.fragment` |
| GPU, scrolling | Adreno 610 on freedreno (Mesa 25.1.8); GPU memory-bandwidth votes added (kernel patch 0021): +8 to +37 % on bandwidth-bound Benchymark stages. **Lists scroll smoothly** since 2026-11-23: lipstick renders tiled (`FD_MESA_DEBUG=gmem`: late frames 23-32 % -> 3-6 %), and `qx1050-displayqos` keeps the little cores out of their power collapse while the display is on, as stock Android's display vote does (median frame interval 33 -> 17 ms). 7.3.6-qx1050 adds the upstream GPU devfreq idle timestamp and scheduler priority fixes | `notes/gpu-perf.md`, `sparse/var/lib/environment/compositor/droid-hal-device.conf`, `sparse/usr/bin/droid/qx1050-displayqos.py` |
| Camera | libcamera 0.8.0 since 2026-12-01 (before: 0.7.2-31) with the GPU software ISP and this repo's patches, rear autofocus, video recording (Venus H.264). Flash: photo flash (LED pre-flash around the capture) and video light from jolla-camera through the PMI632 flash LED's V4L2 flash subdevice (kernel patch 0027). **Tap to focus, ISO and exposure compensation** in jolla-camera (libcamera 0012-0014, camerabin 0012). **Rear camera tuned on a test chart** (2026-11-23, libcamera 0020-0026 and `imx582.yaml`: colour error dE2000 8.65 -> 3.65, exposure settles in about 3 s, refocus stays local). Photo viewfinder 1440x1080 from the 4x4-binned 1984x1488 sensor mode (kabouik's kernel 0081, qtmultimedia 0017, libcamera 0027; the shutter switches to the full 12 MP mode); shutter sound and capture animation (qtmultimedia 0016). The hybris template's `60-multimedia.conf` (camerabin settings meant for droidcamsrc) is gone since 2026-11-30: smoother viewfinder, video at 25-30 fps instead of about 15, Gallery video thumbnails at once. Autofocus: far focus (0028), a stale completion handler on reopen (0029, from libcamera master) and controls such as AF triggers, focus windows and exposure compensation that were dropped (0030, kabouik's fix). One camera part per boot at random misses its probe (-110), still on 7.4; a timer retries it 40 s after boot (on the first 7.4 boot the front camera came only with the retry, 40 s after boot, and the camera app, preloaded at session start, showed no front camera on that boot). Portrait videos play upright (QtMultimedia 0015). **libcamera 0.8.0** (`patches/libcamera-0.8/`, Release 7.qx1050) since 2026-12-01: rear and front camera on the CAMSS PIX node with zero-copy GPU import, debayer 19.1 instead of 26.0 ms per frame at 1440x1080 (rear) and 18.4 ms (front); the IMX582 reports its CSI-2 pixel rate (kernel, since k6), so the full 12 MP mode runs over PIX too; a frame duration fix (frames without statistics reported the minimum frame duration). 0.8 runs upstream's exposure algorithm, so the chart-tuned exposure above is replaced by upstream-style tuning (a luminance target of 0.2, derived from the old target and not yet measured on the chart; exposure time before gain). **In the camera app** since 2026-12-02 with QtMultimedia Release 21: 0019 (Jolla's fix against reopening the camera at start: one lens click instead of several) and 0020 (libcamera 0.8 reports the locations as "Front"/"Back"; without it the app had no front camera to switch to): starts on the main camera, switching to the front camera works. Open: autofocus is slow and sometimes drifts out of focus; video recorded with a headset plugged in uses the built-in mic | `patches/libcamera-0.8/`, `patches/libcamera/` (0.7.2), `patches/qtmultimedia/`, `notes/guix-port-merge.md` |
| Notification LED | mce drives the RGB LED (one multicolor LED, PMI632 LPG) through a new `multicolor` backend in mce-plugin-libhybris: calls green, messages blue, notifications cyan blinking with the screen off, battery full breathing white (2026-10-29) | `patches/mce-plugin-libhybris/`, `sparse/etc/mce/93-qx1050-notification-led.ini` |
| Torch | top-menu flashlight toggle (Jolla's `jolla-settings-system-flashlight`) with the port's `sysfs-flashlight` provider: Jolla's droidmedia-flashlight with the Android camera call replaced by the PMI632 flash LED in torch mode (2026-10-29). | `packages/sysfs-flashlight/`, `sparse/etc/sysfs-flashlight.conf` |
| Bluetooth | works: audio streaming (A2DP) to earbuds; toggling Bluetooth off and on reconnects every time (rechecked on 7.3.6-qx1050). **Bluetooth LE** since 2026-11-08: arm64 defconfig turns BT_LE off, so the port had no LE at all; with it Amazfish bonded two AsteroidOS watches (LE Secure Connections, numeric comparison, time sync, notifications). Link drops seen with the Pixel Watch are on the watch side (`notes/guix-port-merge.md`). WCN3950 debug logging off since 7.3.6-qx1050. Open: Bluetooth sometimes fails to start at boot (error -84); the WCN3950 is not fully powered off when Bluetooth is off; call audio untested (see Call audio) | `kernel/sfos.fragment` |
| Audio | speaker and microphone confirmed, earpiece and speaker in calls (PulseAudio 17 + UCM2 + ohm policy). **No clicks or pops**: the amplifiers switch on after the codec (patches 0019, 0022) and off at the stream mute before the codec stops (patch 0026), which removed the loud click at every PulseAudio idle suspend and at boot (2026-10-29); **no headphone pop** at stream start and stop since 2026-11-30 (wcd937x: the HPH amplifiers switch inside the SoundWire stream, from `mute_stream`, after Jonathan Marek's series for wcd938x; also with the keyboard's key clicks). Speaker louder since 2026-11-08 (HPH Volume 20 while the speaker is on, as in the Guix port). **Headphones** (2026-11-11): plug detection while nothing plays (0069), headset classification (0071), ALSA jack controls (0070), speakers silent on the headphone path (0072), PulseAudio switches profile by itself; plugging in during playback hands the stream over (`qx1050-jack-kick`); unplugging pauses MPRIS players on purpose. The playback stall on an output switch under a running stream is fixed in the UCM HiFi verb (2026-11-12: it builds the whole RX path, the devices only switch their branch; checked by a silent test, a running stream kept moving through a Headphones to Earpiece switch). **Headset microphone** in apps and calls (2026-11-29): the DT routes ADC2 to SWR_INPUT0 (the TX macro's SWR_MIC0), the UCM has a Headset device in HiFi and VoiceCall, the policy switches to it on plug; plain headphones keep the built-in mic. Headset volume buttons work. Internet radio clean since QtMultimedia 0018. **Silent outputs after a call fixed** (2026-12-02, linux-pro1x `7d6f2ea0dc90`): the pop fix switched the HPH amplifiers from `mute_stream` without tracking their state; 7.4 mutes a stream more than once (at trigger and at hw_free), each extra mute ran the power-down again, the class-H buck and flyback user counts went below zero and VPOS/VNEG were never set again, so speaker, earpiece and headphones stayed silent until a reboot (a call made it certain). The PA state is now tracked per channel and switched only on a change; tested on 7.4 with a call on a wired headset and playback after it. The same latent bug is fixed on `sfos-7.3` and `sfos-7.3-k6` (7.3 mutes once; the backport is not run on a device). Open: the headset play/pause button (the kernel sends KEY_MEDIA; lipstick runs without the `droid.qmap` keymap the hybris ports use; under investigation, AGENTS.md section 3); video recording with a headset uses the built-in mic; a scripted test (2026-11-17) left the speaker silent after leaving the Voice Call profile, not reported in use and not rechecked since; the hiss on unplug and impedance detection (reads 0 ohm), not rechecked | `sparse/etc/pulse/`, `sparse/usr/share/alsa/ucm2/`, droid-config-qx1050, linux-pro1x `ef97f2b55`, `20eba939c`, `7d6f2ea0dc90` |
| NFC | **works** (2026-11-26): Jolla's nfcd with the port's `nfcd-nxp-i2c-plugin`, an NCI backend for the NXP PN557 over i2c-dev and the GPIO character device, with no kernel NFC driver bound. It replays the stock NXP HAL's init with TVDD configuration 2, which the board's transmitter needs, and filters the discover command for NCI 2.0. Low-power card detection (plugin 0.1-6, 2026-11-27) removed the faint tick that every polling cycle put on wired headphones; a card is still read, with vibration feedback | [nfcd-nxp-i2c-plugin](https://github.com/moWerk/nfcd-nxp-i2c-plugin), droid-config-qx1050 |
| Settings | hardware feature list (`hw-settings.ini`) declared, which gates sensors, the battery indicator and several Settings items; orientation lock, rotating home screen, sideloading pages. Fingerprint and GNSS declared as hardware features, no pressure sensor (2026-11-27) | `sparse/usr/share/csd/settings.d/hw-settings.ini` |
| SD card | detected, shown in Settings > Storage | |
| USB | usb-moded on configfs: plug notification, charging only, developer mode (192.168.215.16 since 2026-12-04, before that 192.168.2.15), **MTP file transfer** (checked end to end 2026-11-27, also when the gadget already exists), network addresses stable across boots. Unplugged, the DWC3 controller runtime-suspends and its PHY supplies switch off (udev rule, `power/control` auto at bind; Android's init does the same): clean sleeps 29-32 mA instead of 40-42 on the boots where it takes, not on every boot (the 5 s autosuspend timer never elapses when wakes are shorter than that; open). After a boot with the lock screen up the phone stays in charging only until unlocked (usb-moded's policy). k6 adds the SM6115 QUSB2 PHY tuning (under test) | `sparse/etc/usb-moded/`, `sparse/usr/bin/droid/qx1050-usb-gadget.sh`, `sparse/lib/udev/rules.d/70-qx1050-usb-runtime-pm.rules` |
| Boot | straight from the Android bootloader: SailfishOS boot image in `boot_<slot>`, no second bootloader (2026-10-29); the slot is marked successful after every boot (qbootctl). The HADK boot image (droid-hal-img-boot-qx1050) packs the kernel, the DTB and hybris-initrd in the format this bootloader takes (Image.gz with the DTB appended, header v0), with `audit=0` and the boot splash. The PMIC RTC is built in since k2: the clock is right from the first kernel line instead of starting at 1970. User session at 14 s, lipstick ready at about 22 s (measured on the bring-up layout). **Journal:** SystemMaxUse=1G and `qx1050-journal-keep` keep each boot's last journal file in `/var/log/journal-unclean/` (2026-11-11), crashes included | `notes/boot.md`, droid-hal-img-boot-qx1050 |
| Alarm | **power-off alarm works**: the phone switches itself on at a Clock alarm and rings (dsme programs the PMIC RTC relative to its own clock; Linux cannot set that RTC, TrustZone) | |
| Modem | the intermittent watchdog crash shortly after boot ("DOG detects stalled initialization", 12 of 25 boots) was a 7.3 qrtr HELLO race that left the modem without the rmtfs announcement; fixed by kernel patch 0029 (from the Lenovo TB-J606L port): 0 crashes in the boots since 2026-10-30; 7.3.6-qx1050 keeps it in place of upstream's later variant. Incoming calls: the modem preparation sets the voice domain to cs-preferred at every modem start (ps-preferred while `qx1050-imsd` runs, for VoLTE), and ofono patch 0021 registers for call notifications: incoming calls ring awake and suspended (2026-10-30). The modem wakes the phone from sleep for SMS and calls (0058-0060). **Open: any modem crash (a subsystem restart) resets the phone into 900e crash-dump mode a second after the recovered modem is up**, with nothing in the log, unless Wi-Fi was power-cycled once after boot; `qx1050-wifi-cycle.service` does that (connman Wi-Fi off and on) and every recovery since completes; since 2026-11-27 it no longer holds up the boot while it waits for wlan0. Root cause unknown; a PMIC L8 lead was inconclusive and the condition needs a SIM | `notes/modem-dog-crash.md`, `notes/modem-recovery-crash.md`, `sparse/usr/bin/droid/qx1050-wifi-cycle.sh` |
| Vibration | **works**, including the fingerprint unlock and NFC feedback (2026-11-27): ngfd ffmemless, AW86224 at gain 7 / drive 100 (`tools/haptics-tune.sh` sweeps both). Every effect the keyboard and touch events use is listed: an effect that is not listed gets a default with no play time, its requests never end, and ngfd stopped vibrating after about an hour | `sparse/usr/share/ngfd/plugins.d/60-qx1050-ffmemless.ini`, `sparse/etc/modprobe.d/aw86224.conf`, droid-config-qx1050 |
| Volume keys | work (lipstick + PulseAudio mainvolume), also for the call volume and on a wired headset | |
| Camera button | **hold it to open the camera** while the phone is unlocked (2026-11-11, author): one gpio-key, KEY_CAMERA, no focus stage. Qt's evdev keymap has no KEY_CAMERA, so lipstick-jolla-home's own shutter handler never sees it; a user service makes the same `com.jolla.camera.ui.showViewfinder` call after a 0.6 s hold, only with the lock screen down and the display on, never from the lock screen (against pocket presses). A press also wakes the phone to the lock screen, **from deep sleep too** (author, off USB after a minute asleep), although the DT key carries no `wakeup-source`; why it wakes is not traced | `sparse/usr/bin/droid/qx1050-camera-key.py`, `sparse/usr/lib/systemd/user/qx1050-camera-key.service` |
| Hardware keyboard | German QWERTZ and, since 2026-11-19, an ANSI (us) variant, Fn legends on AltGr (level 3). **Landscape lock while the keyboard is open** (2026-11-11, author): a user service sets lipstick's orientation lock to landscape when the slide opens and restores the user's own setting when it closes, also across a reboot (`qx1050-slide-orientation`, idea after Adam Pigg's harbour-taskswitcher and Kimmo Lindholm's tohkbd2). The slide switch reads 0 when open, the opposite of the kernel's convention, as mce expects it here. Fast typing: kabouik's fix for keys pressed during the last matrix scan, which were lost, and a 5 ms poll while a key is held (kernel patch 0073, from his Guix port). **Any key wakes the display** (2026-11-23, `qx1050-kbd-wake`: mce wakes only on Esc), from suspend too; the keyboard no longer goes dead after a resume (kernel patch 0079: the scan ran after the I2C controller had suspended). **Virtual keyboard** (2026-12-02): the hybris template's portrait screen rotation default (`screen-rotation.txt`, angle 0) is kept and only its lock removed; with the key unset Silica sized the virtual keyboard wrong on this portrait-native panel, a black bar over half the screen in portrait and over the text in landscape (found by Arseniy Movshev / dodoradio on his Pro1-X; A/B-tested on the author's) | `sparse/usr/share/X11/xkb/symbols/fxtec_vndr/pro1x`, `sparse/usr/bin/droid/qx1050-kbd-wake.py`, kernel 0073, 0079, droid-config-qx1050 `a334d5a` |
| Keyboard slide, backlight | mce drives both; DT reports the slide the way mce reads it. The backlight follows the slide and the display (2026-10-30): `sfos-dt` had inverted the LED with the slide switch, which kept it lit with the keyboard closed (kernel patch 0028). Since 2026-11-23 it also lights with display auto brightness on (mce scaled the on/off LED by the light sensor down to 0; one table step at 100 %) | `sparse/etc/mce/`, kernel patches `sfos-dt`, 0028 |
| GNSS | **fix under open sky** since 2026-11-06 (3-5 m, 1 Hz through a 2.5 h drive at up to 140 km/h). The modem gets its MCFG files (`qx1050-modem-pr.service`; without them it heard no satellite) and keeps its EFS across boots (rmtfs on files in /var/lib/rmtfs, seeded once from the partitions, which stay read-only). Position reaches SailfishOS through `geoclue-provider-hybris-qmi`: Jolla's geoclue-hybris with a QMI LOC backend over QRTR in place of the Android HAL (session start, stop, idle exit, satellites, time and position injection). Assistance: the GNSS engine comes up locked for injected data; the modem preparation unlocks it, and the provider downloads and injects XTRA orbit data when less than a day is left. Cold start on the patio: about 13 s to first fix with XTRA, about 4 min with time only (2026-11-08). The provider holds mce's CPU keepalive while a session runs (0.2.24-3, verified 2026-11-17; positions with the screen off and off USB still to be checked outdoors); Pure Maps updated about once a minute while the modem fixed at 1 Hz (app or velocity path, not the provider) | `notes/gnss.md`, `packages/geoclue-provider-hybris-qmi/`, `scripts/qmi-loc-*.py` |
| Lock code, encryption | **lock code works** (asked at the first boot, then the lock screen as on Jolla's devices; fingerprint unlock beside it; the images create the device lock's code store). Home encryption is not set up yet; both images keep root and home apart (LVM volumes, or root and home partitions in the HADK kickstart), which it needs | `notes/lvm-encryption-plan.md`, `notes/flashable-images.md` |
| Fingerprint | **works: enrol from Settings, unlock on the lock screen** (since 2026-11-11; 20 of 20 lock screen unlocks after a reboot, author). The MicroArray sensor hangs off a TrustZone-owned SPI bus and is driven by the stock `mafp` trusted app through Bartosz Wróbel's out-of-tree qseecomtee driver and qsee-supplicant; `sailfish-fpd-mafp` (this repo) implements `org.sailfishos.fingerprint1` on that protocol, Jolla's `sailfish-devicelock-fpd` gives Settings its Fingerprint section. The three hard hangs of 2026-11-09 were two stacked kernel bugs (a listener round cap that counted served requests, and mainline tzmem passing a positive firmware status through `ERR_PTR()`); both fixes are in the daily kernel (linux-pro1x). Open: the match rate (about one touch in three matched in the first tests), the sensor interrupt (the daemon polls), sensor power stays on; the daemon reloads a dead TA instance by itself after three refused commands (0.1.1, not yet exercised) and says why an enrolment sample was not taken (0.1.2). Needs the stock `mafp.mbn` (not redistributable) | `notes/fingerprint.md`, `packages/sailfish-fpd-mafp/`, `packages/qsee-supplicant/`, `kernel/patches-fp/` |
| Performance | Benchymark: CPU about as hybris; storage 76/86 MB/s write/read (was 72/48); GPU +8 to +37 % with the bandwidth votes; zram swap; smooth list scrolling (see GPU, scrolling) | `notes/gpu-perf.md` |
| Not done yet | Kernel: 7.4 is a release candidate; sleep current and vmin not re-measured on 7.3.6 or 7.4; the upstream qrtr HELLO change over a series of cold boots. Packaging: OBS builds and OTA updates, firmware read from the partitions instead of a package. Modem: a modem crash resets the phone into 900e mode (see Modem), Jolla's emergency location plugin, VoLTE calls through the daemon and outgoing, data after a GSM/LTE change, SMS and PIN with ofono Release 4, a second SIM, IPv6 and roaming untested. Audio: the earpiece mode check in a call, the headset play/pause button, video recording with the headset mic, Bluetooth audio in calls, echo canceller. Camera: autofocus quality, the 0.8 exposure target (0.2) not yet measured on a chart, 12 MP photo and video in the camera app on 0.8 not yet checked, the random probe failure (-110) still seen on 7.4 and caught by the retry timer. Bluetooth: the boot failure (-84) and a real power-off of the WCN3950. Fingerprint: match rate, sensor interrupt. Encryption of home. Not rechecked since 2026-11-11: the USB gadget dying after the first suspends (`HS-PHY not in L2`) and a phone coming up in charging-only mode after a replug, Wi-Fi answering only while the screen is on, and a camera recording that froze the viewfinder and was followed by a crash (log lost, not reproduced in a streamed retest). Untested: gyroscope | |

## Custom boot splash

On the Pro¹-X the first logo after power-on (Android) is drawn by the signed firmware and
cannot be changed. Its `splash` partition, which on the Pro¹ held the boot logo, is ignored:
tested with the Pro¹'s format (`DDPH` header) and with Qualcomm's UEFI format (16 KiB of
zeros, then a BMP). Since this port boots its own kernel and initramfs, the screen after the
Android logo is ours: instead of the scrolling kernel console the phone shows a full-screen
image until the SailfishOS UI takes over.

On the HADK image the splash comes from droid-hal-img-boot-qx1050: its `initrd-qx1050/`
overlay draws `splash.ppm` on `/dev/fb0` with busybox `fbsplash` and never holds up the boot.
For the LVM and bring-up images:

1. Draw a 1080x2160 image (portrait; for a landscape design rotate it 90° before export).
   The default is `initramfs/splash/horizon-sailfish-portrait-memeline-74.png` (GIMP source:
   the `.xcf` next to it).
2. Build the initramfs: `scripts/build-initramfs.sh busybox` takes the default image,
   `SPLASH=my.png` another one (PNG, BMP or PPM; converted with ImageMagick), `SPLASH=`
   none.
   `initramfs/init` draws it on `/dev/fb0` with busybox `fbsplash` as its first step.
3. Build the boot image with `scripts/build-bootimg.sh`: its default command line keeps the
   console off the screen (`console=ttyMSM0` only, `logo.nologo`,
   `vt.global_cursor_default=0`), so nothing draws over the image.
4. Flash `boot_a` (`fastboot flash boot_a`, or `dd` to `/dev/disk/by-partlabel/boot_a` from
   SailfishOS).

A few frames of glitches remain between the Android logo and the splash, while the display
driver takes over. Details in `notes/boot.md`.

Getting it running is not yet a download-and-flash affair: the firmware is not public, and
both images are built from the repositories (AGENTS.md section 5). Read AGENTS.md and
`notes/` before trying.

## Layout

The port spans seven public repositories (table in AGENTS.md section 1):

- **This repository**: the bring-up history and everything that is not packaging, below.
- [linux-pro1x](https://github.com/moWerk/linux-pro1x): the kernel tree, the Pro1-X series on
  Linux 7.4-rc5 (`sfos-7.4`) and 7.3 (`sfos-7.3`, `sfos-7.3-k6`), one commit per feature; **the source of truth for the kernel**.
- The mainline HADK's packaging repositories
  ([kernel-adaptation-simplified](https://github.com/sailfishos-open/kernel-adaptation-simplified)):
  [kernel-adaptation-qx1050](https://github.com/moWerk/kernel-adaptation-qx1050) (kernel,
  modules, DTB; `linux` is a submodule pointing at linux-pro1x),
  [droid-hal-img-boot-qx1050](https://github.com/moWerk/droid-hal-img-boot-qx1050) (the boot
  image), [droid-config-qx1050](https://github.com/moWerk/droid-config-qx1050) (device
  configuration, patterns, kickstart), [droid-hal-version-qx1050](https://github.com/moWerk/droid-hal-version-qx1050)
  (`hw-release`), and a firmware package that is not public.
- [nfcd-nxp-i2c-plugin](https://github.com/moWerk/nfcd-nxp-i2c-plugin): NFC.

In this repository:

- `AGENTS.md`: the guide for coding agents and reviewers: repositories, install layouts,
  safety rules, triage, crash logs, build and install.
- `scripts/image-rootfs.sh`, `make-flashable-image.sh`, `flash-pro1x-sfos.sh`: the LVM image
  (a clean root pinned to a tested package list, the sparse LVM image with `md5.lst`, and the
  flash script, which **erases userdata**).
- `scripts/repos.sh`, `stage1-base.sh`, `stage2-device.sh`, `install-on-nixos.sh`,
  `sfos-boot-once.sh`, `sfos-kernel-install.sh`, `fetch-*.sh`: the bring-up dual boot with
  NixOS (historical). `build-initramfs.sh` and `build-bootimg.sh` serve both.
- `droid-config-qx1050/`: an **older copy** of the device configuration (sparse tree,
  kickstart post scripts); the droid-config-qx1050 repository is current and differs in
  about 30 files. Paths in the table above are relative to either.
- `patches/`: patch series for middleware built here: ofono, libcamera (0.7.2) and
  libcamera-0.8, qtmultimedia, connman, mce-plugin-libhybris, gst-plugins-good. Each folder has a README with the base,
  the Release and the tested state.
- `packages/`: RPM sources built for the port: qrtr, rmtfs, tqftpserv (linux-msm),
  protobuf-c, libssc, hexagonrpc and `sensorfw-qt5-ssc` (sensors), `sensorlogd` (steps),
  `qx1050-voicecall` (call audio), `libcamera-qx1050`, `sysfs-flashlight` (torch),
  `geoclue-provider-hybris-qmi` (GNSS), `sailfish-fpd-mafp` and `qsee-supplicant`
  (fingerprint), `qbootctl` (A/B slot), `kernel-qx1050` (kernel update package, draft). Each
  has a README with its tested state.
- `kernel/`: the exported kernel series `patches-7.3/` (stops at 0081; later work is only in
  linux-pro1x), `HANDOVER.md` (origin, upstream status and device test of each patch),
  `patches-fp/` (the fingerprint fixes, now in linux-pro1x), the config fragments and
  `build-kernel.sh`.
- `tools/`: `ffrumble.c` (force-feedback test), `audio-loopback-test.sh` (mic-vs-speaker
  oracle, lets audio bring-up run without a listener), `haptics-tune.sh`, `qgsleep/` (a kernel
  module that reads the PMIC fuel gauge's sleep samples: the sleep-current meter behind every
  figure in `notes/sleep.md`), `volte/` (the VoLTE probe, a one-client QMI data test and the
  IMS stand-in, `notes/volte.md`).
- `notes/`: design and investigation notes (`boot.md`, `sleep.md`, `gnss.md`,
  `sensors-design.md`, `modem-dog-crash.md`, `modem-recovery-crash.md`, `guix-port-merge.md`,
  `lvm-encryption-plan.md`, `flashable-images.md`, `fingerprint.md`, `waydroid.md`,
  `upstream-glink-wakeup.md`, `volte.md`), kernel config, mer-kernel-check output, stage logs,
  `research/` (reports on what existing mainline ports already solved), `upstream.md` (items
  worth sending upstream).

The kernel has been an own tree since 2026-10-26. The HADK build uses the full
`sfos-qx1050_defconfig` in kernel-adaptation-qx1050. Outside the SDK, `kernel/build-kernel.sh`
configures from `arm64 defconfig` plus `kernel/pro1x.fragment` (the board) and
`kernel/sfos.fragment` (what SailfishOS needs: cgroup v1, quota netlink, netfilter legacy,
IPsec, PPP/L2TP, Bluetooth profiles and LE, PM_AUTOSLEEP) in a rootless podman container with
the Debian cross toolchain, and fails if a fragment line does not survive Kconfig. The NixOS
flake is no longer used.

## Things that look odd on purpose

- **Sound card re-probe at boot** (`qx1050-audio-reprobe.service`): on some early kernel
  builds the first instance of the sm4250 card streamed silence although the DSP streams and
  codec and amplifiers were powered; re-creating the card after one PCM stream had run made it
  play. Not needed since kernel kd1 (2026-11-12) and disabled in `/etc/sysconfig/qx1050-audio`,
  where it can be turned back on. `qx1050-audio-selftest.service` (a bring-up unit that logs
  PLAYS/SILENT) is no longer enabled; start it by hand.
- **Slide switch inverted in the DT** (`sfos-dt.patch`): mce reads `SW_KEYPAD_SLIDE` as 1 =
  closed (N900 convention) and has no option to invert; the kernel's hall switch follows
  `input-event-codes.h` (1 = slid out). The inversion lives only in the SailfishOS kernel.
- **Fn keys as KEY_RIGHTALT**: SailfishOS's Qt 5.6 evdev keyboard handler drops scancodes
  outside its keymap, so KEY_FN never reaches a client; the hybris Pro1 port used AltGr too.
- **piggz's PulseAudio** (`pulseaudio-17.0+git2+master.20260702` from
  `nemo:devel:hw:pine:dontbeevil`): Jolla's 17.0+git1 aborts in `pa_alsa_ucm_set_port()`
  when two UCM verbs declare a device of the same name (fixed upstream 2024-01).
- **Template files**: `etc/ohm/*`, `etc/dbus-1/system.d/ohm-policy.conf`,
  `etc/pulse/x-maemo-*.table`, `var/lib/nemo-pulseaudio-parameters` come from
  mer-hybris/droid-hal-configs. droid-config-qx1050 gets them through its
  `droid-configs-device` submodule; this repo's old copy carries them as files. Two template
  files are removed on purpose: `60-multimedia.conf` (camerabin settings for droidcamsrc) and
  ofono's `noplugin.conf` (it disabled the qmimodem plugin).
- **tmpfiles mask** (`etc/tmpfiles.d/sailfishos-cgroups.conf`): kernels without cgroup v1
  make `systemd-tmpfiles-setup` fail and with it the user session; kept for such kernels.
- **Everything copied to the device must be root-owned** (`tar --no-same-owner`,
  `cp --no-preserve=ownership` in the scripts): firejail's `fcopy` aborts on a file whose owner
  has no passwd entry, and sailjail copies `/etc/pulse` into every sandbox, so one file with a
  build-host uid there makes every sandboxed app (Camera, Browser) fail to start with only
  "application specific booster is not available" in the journal.

## Packages taken from outside Jolla's repositories

| Package | From | Why |
|---|---|---|
| pulseaudio 17.0+git2+master.20260702 | nemo:devel:hw:pine:dontbeevil | UCM assertion fix |
| ofono 2.12.0+git5, Release 4 | built here: sailfishos-native/ofono at 2.12 plus `patches/ofono/` (QRTR slot driver, IPA data path, call notifications, IMS profile index, upstream security and qmimodem fixes); ell 0.70 from nemo:devel:hw:pine:dontbeevil | QRTR modem, mobile data, VoLTE |
| libqmi, libqmi-utils, libqrtr-glib | nemo:devel:hw:native-common | qmicli for the UIM provisioning session |
| libcamera 0.8.0-7.qx1050 | built here: upstream v0.8.0 with mlehtima's packaging plus `patches/libcamera-0.8/` (the 0.7.2 series in `patches/libcamera/`) | software ISP autofocus and exposure, sensor tuning, libcamerasrc fixes, zero-copy GPU import |
| qt5-qtmultimedia 5.6.2+v4l, Release 21 | built here: mlehtima's v4l branch plus `patches/qtmultimedia/` | camerabin on libcamerasrc, video orientation, playbin3, camera reopen fix, libcamera 0.8 |
| nfcd-nxp-i2c-plugin 0.1-6 | built here, own repository; nfcd from Jolla's repositories | NFC without an Android HAL |
| mesa (freedreno), qt5-qtwayland, libevent | nemo:devel:hw:native-common | GPU, compositor, libcamera |
| qrtr, rmtfs, tqftpserv | built here from linux-msm | modem EFS (files in /var/lib/rmtfs) and MCFG |

What the Jolla stack lacks for a mainline Qualcomm phone, and what this port uses instead:
oFono with a QRTR modem in the slot manager (`patches/ofono/` 0019, after the gobi slot shim),
a sensorfw adaptor for the ADSP sensors (`packages/sensorfw-qt5-ssc/`), jolla-camera on
libcamerasrc (`patches/qtmultimedia/`), a GNSS provider over QMI LOC
(`packages/geoclue-provider-hybris-qmi/`), NFC without the Android HAL (nfcd-nxp-i2c-plugin),
and an IMS client for VoLTE (`qx1050-imsd`, a prototype).

## How a session works

The phone sits on USB in developer mode (192.168.215.16; images before 2026-12-04: 192.168.2.15) or on Wi-Fi. Packages, the kernel and
the boot image are built with `mb2` and kernel-adaptation-simplified's `build_packages.sh` in
the SailfishOS Platform SDK against an aarch64 target (AGENTS.md section 5, with the traps:
patches applied in the tree, a new target snapshot per change, a raised Release for every
kernel build). A kernel test cycle on the HADK image:

1. Back up `boot_<slot>` (the slot from `androidboot.slot_suffix`) and copy it off the phone;
   copy `/lib/modules/<release>` aside if the release name does not change.
2. Install kernel-adaptation and img-boot **in one rpm transaction** and check rpm's exit code.
3. Write the boot image to `boot_<slot>` with `dd`, compare the md5 of the partition's first
   bytes with the image's, then reboot.
4. Check ssh, Wi-Fi, the modem and IMS, the sound card and `systemctl --failed` before anything
   else. An unattended run has a health gate and a rollback to the previous image.

This ABL refuses `fastboot boot`, so every test kernel is a flash; a kernel that does not boot
is undone from fastboot with the backup (AGENTS.md section 2). Sleep current is read from the
fuel gauge with `tools/qgsleep` over windows with USB power off.

## Credits

nyymi609 (NixOS port, kernel patches, UCM, haptics driver, the voice-call helper), Adam Pigg /
piggz (PinePhone port and the native branch of droid-hal-configs, the PulseAudio build),
Mister_Magister / Michał Szczepaniak (freedreno config via the Moto X 2014 port, the Pro1
German layout push, the mainline HADK and its five-repository layout, the ofono patch "a
registered LTE modem counts as attached", 0036), Kabouik / mlaparie (hybris Pro1-X mce configs;
the Guix port of the Pro1-X, from which Bluetooth LE, the GNSS engine unlock, the louder
speaker, the modem wake filter, the BT UART and IPA wake hygiene, the fast-typing fix, the rear
camera's EEPROM and the IMX582 binned mode were taken; the libcamerasrc fix for dropped
controls, libcamera 0030; showing 81voltd on this phone), TheKit/NotKit
(xkeyboard-config-pro1), Dylan Van Assche (libssc, the Sensor Core library every sensor here
goes through), Arseniy Movshev / dodoradio (asteroid-sensorlogd, the step logger
`packages/sensorlogd` ports, with its QML module; the second Pro1-X, on which the kernel
bundles were first used; the virtual keyboard fix, the screen rotation default), haltia-de (the Lenovo TB-J606L port: the qrtr HELLO fix 0029, the
fastrpc and SMP2P sleep fixes 0032-0034, the psci late init 0038), Stephan Gerhold (q6voice),
Milan Zamazal (software-ISP autofocus for libcamera), Barnabás Pőcze (the libcamerasrc
completion handler fix, libcamera 0029), Jonathan Marek (the wcd938x headphone pop fix that
the wcd937x one follows), Andrew Branson / Jolla (QtMultimedia's playbin3 change and the
camera reopen fix, 0018 and 0019), Richard Acayan (81voltd, the model for the IMS stand-in),
Konrad Dybcio (the sm6115 cluster idle-state fix of 2023 that 0045 repeats, the QUSB2 tuning
in k6), Michael McAllister, Vladimir Bely, Jie Zhang and Stanislavs Nilovs (upstream and
pending fixes carried in linux-pro1x, named on their commits), Bartosz Wróbel (the qseecomtee
driver and qsee-supplicant behind the fingerprint support), the sailfish-fpd-community
contributors (the D-Bus side of the fingerprint daemon), the sailfishos-native and
sailfish-on-dontbeevil contributors, moWerk (author, device owner, every ground-truth test,
the boot splash artwork). The splash background is a free stock photo by Archie Pryke on
Pexels.

See `notes/upstream.md` for what should go back to the projects above, and the commit
history of this repository and of linux-pro1x for the day-by-day record.
