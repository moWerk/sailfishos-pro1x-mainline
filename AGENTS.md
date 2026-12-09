# AGENTS.md: working on the SailfishOS Pro1-X mainline port

A guide for coding agents (Codex and others) and for the people who review their
work. Read it before you change anything or touch a phone. It was written on 2026-12-01 from
the files in this repository and the five packaging repositories; where it says "unsure", the
files did not settle the question.

## 1. What this port is

SailfishOS on the F(x)tec Pro1-X (codename qx1050, Qualcomm SM6115, "bengal") on its own
kernel built from mainline Linux. There is **no libhybris and no Android userspace**: the
hardware is driven by mainline drivers (freedreno, ath10k, q6afe/q6asm audio over the ADSP,
qrtr/QMI for the modem, CAMSS for the cameras, the ADSP Sensor Core for sensors). Many
SailfishOS components that expect Android HALs are replaced or patched.

### The repositories

| Repository | What lives there |
|---|---|
| [moWerk/sailfishos-pro1x-mainline](https://github.com/moWerk/sailfishos-pro1x-mainline) (this one) | The bring-up history and everything that is not packaging: `notes/` (design and investigation notes, read these first for any subsystem), `patches/` (patch series for middleware packages: ofono, libcamera, qtmultimedia, connman, mce-plugin-libhybris, gst-plugins-good), `packages/` (sources of the port's own RPMs: sensors, voice call, GNSS, fingerprint, qrtr/rmtfs/tqftpserv, ...), `kernel/` (the exported kernel series and its status table), `scripts/` (rootfs, image and flash tools), `tools/` (test helpers), `initramfs/`, and an older copy of the device configuration in `droid-config-qx1050/`. Kernel bundles are published as prereleases here. |
| [moWerk/linux-pro1x](https://github.com/moWerk/linux-pro1x) | The kernel tree: the Pro1-X series on Linux 7.4-rc5 (branch `sfos-7.4`) and on 7.3 (`sfos-7.3`, `sfos-7.3-k6`), one commit per feature. **This is the source of truth for the kernel**; `kernel/patches-7.3/` in this repo stops at 0081 and lacks the later commits. |
| [moWerk/kernel-adaptation-qx1050](https://github.com/moWerk/kernel-adaptation-qx1050) | Packages the kernel, modules and DTB (mainline HADK, kernel-adaptation-simplified). `linux` is a submodule pointing at linux-pro1x; `sfos-qx1050_defconfig` is the full config the phone runs. |
| [moWerk/droid-hal-img-boot-qx1050](https://github.com/moWerk/droid-hal-img-boot-qx1050) | Packs the installed kernel and the hybris-initrd into a boot image the Pro1-X's Android bootloader (ABL) accepts (`qx1050-mkbootimg.sh`: Image.gz with the DTB appended, header v0, 4 KiB pages). |
| [moWerk/droid-config-qx1050](https://github.com/moWerk/droid-config-qx1050) | Device configuration (sparse files: UCM, PulseAudio policy, mce, ngfd, udev, systemd units, helper scripts), patterns (package list) and kickstart. **Current copy** of the device configuration; the `droid-config-qx1050/sparse` folder in this repo is older and differs in about 30 files. |
| [moWerk/droid-hal-version-qx1050](https://github.com/moWerk/droid-hal-version-qx1050) | The version package (`hw-release`). |

The four packaging repositories (kernel-adaptation, img-boot, droid-config, droid-hal-version)
plus a firmware package make up the five-repository layout of the mainline HADK
([sailfishos-open/kernel-adaptation-simplified](https://github.com/sailfishos-open/kernel-adaptation-simplified)).
The firmware package is **not public**: much of the firmware is signed for this phone and
comes from its own partitions (section 8). NFC has its own
repository, [moWerk/nfcd-nxp-i2c-plugin](https://github.com/moWerk/nfcd-nxp-i2c-plugin).

### Which layer owns what

- **Kernel** (linux-pro1x): device tree, drivers, anything visible as a wrong or missing
  `/dev/input` event, sysfs attribute, ALSA control, V4L2 node, or a dmesg error.
- **Device configuration** (droid-config-qx1050): ALSA UCM2 (`/usr/share/alsa/ucm2/Pro1X/`),
  PulseAudio policy (`/etc/pulse/xpolicy.conf*`), mce (`/etc/mce/9x-qx1050-*.ini`), ngfd
  vibration effects (`/usr/share/ngfd/plugins.d/60-qx1050-ffmemless.ini`), the keyboard layout
  (`/usr/share/X11/xkb/symbols/fxtec_vndr/pro1x`), udev rules, systemd units, the helper
  scripts in `/usr/bin/droid/qx1050-*`, compositor environment
  (`/var/lib/environment/compositor/droid-hal-device.conf`).
- **Patched middleware** (this repo, `patches/<package>/`): ofono (QRTR slot driver, IPA data
  path, call notifications, IMS profile, upstream security fixes), libcamera (software ISP
  autofocus and exposure, sensor tuning), qtmultimedia (camerabin on libcamerasrc, playbin3),
  connman, mce-plugin-libhybris (multicolor LED), gst-plugins-good.
- **Own packages** (this repo, `packages/`): sensorfw SSC adaptors, libssc, hexagonrpc,
  qx1050-voicecall (call audio helper), geoclue-provider-hybris-qmi (GNSS over QMI LOC),
  sailfish-fpd-mafp and qsee-supplicant (fingerprint), sysfs-flashlight, qbootctl, and others.
  Each has a README with its tested state.

### Three install layouts exist; find out which one you are on

The port went through three ways of installing. Scripts and traps differ between them.

| Layout | How to recognise it | Kernel updates |
|---|---|---|
| A. Bring-up dual boot with NixOS (historical) | `/mnt/nixos` exists; the root is a directory on the NixOS ext4 | `scripts/sfos-kernel-install.sh` |
| B. Image built by this repo (`scripts/image-rootfs.sh` + `make-flashable-image.sh`, LVM on userdata, `initramfs/init-lvm`) | no `droid-config-qx1050` RPM installed (`rpm -q droid-config-qx1050` fails), no `/mnt/nixos` | the kernel bundles published as prereleases (section 5) |
| C. HADK image from the five repositories | the query below lists the packages | RPMs from the five repositories, then a hand flash (section 5) |

Run these first and say which layout you found in your notes:

```sh
uname -r
rpm -qa | grep -E 'kernel-adaptation|img-boot|droid-config-qx1050'
ls -d /mnt/nixos
```

## 2. Safety rules for any agent touching a phone

These are not style preferences. Each one comes from a phone that was crashed or nearly lost.

1. **Never flash, erase or restore `persist`, `modemst1`, `modemst2`, `fsg` or `fsc`.** They
   hold the device's calibration and modem state; they are unique per phone and are not in
   any backup you have. More generally: write no partition other than the one the task needs
   (normally only the current `boot_a` or `boot_b`). `scripts/flash-pro1x-sfos.sh` refuses the
   names above in its `flash()` wrapper, but its `fastboot erase` and `vbmeta` calls do not go
   through that wrapper; do not copy fastboot lines out of scripts.
2. **Read every script before you run it**, including the ones in this repo and in release
   bundles. Know which partition it writes and what it erases.
3. **`scripts/flash-pro1x-sfos.sh` erases userdata.** It is for a fresh install only, never for
   a kernel update.
4. **Never dump a whole register map or pin tree from debugfs.** Reading a PMIC's entire
   regmap (`/sys/kernel/debug/regmap/*/registers`) crashed this phone into Qualcomm's 900e
   crash-dump mode; a full `/sys/kernel/debug/gpio` read froze it. Read named registers or
   pins only.
5. **Back up the boot partition and copy the backup off the phone before you flash a kernel.**
   This ABL refuses `fastboot boot` ("unknown command", `notes/boot.md`): every test kernel is
   a flash, and a kernel that does not boot can only be undone from fastboot with a backup you
   hold on the computer.
6. **Keep the old kernel's modules.** If the new kernel uses the same release name as the old
   one (`uname -r`), the install overwrites `/lib/modules/<release>`: copy it aside first.
7. **Keep the phone on a charger** during any update, and never leave a hung phone to drain.
   Do not hold the power key to reset a hung phone if you want its crash log (section 4).
8. **No secrets in commits, issues or logs you post:** IMEI, IMSI, serial numbers, MAC
   addresses, Wi-Fi names, positions, passwords. Modem and GNSS logs contain them: strip them.
9. Do not enable the fingerprint daemon (`sailfish-fpd-mafp`, `qsee-supplicant`) on a kernel
   without the TEE listener and tzmem fixes (`kernel/patches-fp/`, in linux-pro1x since the
   fingerprint commits): the combination hung the phone hard. `notes/fingerprint.md`.
10. Do not give any systemd unit `Wants=` or `Requires=` on ofono: the modem preparation
    starts ofono when the modem is ready; an ofono started earlier leaves the phone without a
    modem for the whole boot (commit 90b5486).

### Rolling back a kernel

- **Phone still boots:** write the backup back to the same slot (`dd` to
  `/dev/disk/by-partlabel/boot_<slot>`, the slot from `androidboot.slot_suffix` in
  `/proc/cmdline`), verify it (below), reboot. The bundles ship a `rollback-*.sh` that does this.
- **Phone does not boot:** power off, hold Volume Down while powering on to reach fastboot,
  then `fastboot flash boot_a <backup.img>` (or `boot_b`, whichever slot you wrote) and
  `fastboot reboot`.

## 3. Triage: find the layer before you write code

A symptom on a phone that runs a mainline kernel is **not** a kernel bug by default. Most of
what users notice is decided in userspace configuration. Writing a kernel patch for a
userspace problem costs a kernel build, a flash, a rollback risk, and leaves a patch nobody
upstream will take.

### Checklist

The tools named below may not be installed: `evtest`, `v4l2-ctl` and `media-ctl` come from
the repositories (v4l-utils), `cam` from `libcamera-tools`. Install them with `pkcon` or
`zypper` as root; they are read-only diagnostics.


1. **State the symptom exactly** and on which kernel (`uname -r`) and layout.
2. **Look at what the kernel delivers**, with read-only tools:
   - input: `evtest` on the device (list with `cat /proc/bus/input/devices`);
   - audio: `cat /proc/asound/cards`, `amixer -c 0 contents` for named controls, `dmesg`;
   - camera: `cam -l` / `cam -c 1 --capture=10` (libcamera-tools), `v4l2-ctl --list-devices`,
     `media-ctl -p`;
   - power, LEDs, sensors: the attribute under `/sys/class/...`;
   - any driver: `dmesg` errors at probe and at the moment the symptom happens.
3. **If the kernel output is correct, the problem is above it.** Usually it is one of:

   | Area | Where to look first |
   |---|---|
   | Key mapping | Qt's evdev keymap in the compositor, the xkb symbols file, mce's `[EVDEV]` section (`/etc/mce/90-qx1050-evdev.ini`), udev input properties |
   | Audio routing, volumes, mics | UCM2 verbs in `/usr/share/alsa/ucm2/Pro1X/`, PulseAudio policy `xpolicy.conf` and `xpolicy.conf.d/`, `qx1050-voicecall` for calls, `pactl list cards` |
   | Vibration, LED, display behaviour | ngfd's ffmemless effect list (an effect that is not listed gets a default with no play time and jams ngfd), mce ini files, `mcetool` |
   | Calls, SMS, mobile data | ofono (`patches/ofono/README.md`), `/usr/bin/droid/qx1050-modem-prep.sh`, connman |
   | Camera | libcamera simple pipeline + software ISP (`patches/libcamera/`, sensor tuning `imx582.yaml`), qtmultimedia camerabin (`patches/qtmultimedia/`), environment files under `/var/lib/environment/` |
   | Sensors | sensorfw SSC adaptors, libssc, hexagonrpcd |

4. **Go to the kernel only with evidence** that the kernel is wrong: a wrong or missing event
   code in evtest, a missing sysfs node, a DAPM path that never powers, a probe error. Put that
   evidence in the commit message.
5. **Check whether a userspace fix exists in other SailfishOS ports.** The hybris template
   [mer-hybris/droid-hal-configs](https://github.com/mer-hybris/droid-hal-configs) (the
   `droid-configs-device` submodule of droid-config-qx1050) often shows how Jolla's devices map
   a key or route audio, and the README's "Things that look odd on purpose" lists places where
   the port already had to bend around SailfishOS userspace.
6. **Change one thing at a time.** After two attempts that do not fix it, stop and collect a
   better diagnostic instead of trying a third guess.

### Worked example: the headset play/pause button

Symptom: the button on a wired headset does not play or pause music. Solved 2026-12-07 at step 3
(droid-config: `QT_QPA_EVDEV_KEYBOARD_PARAMETERS=keymap=/usr/share/qt5/keymaps/droid.qmap` in
`/var/lib/environment/compositor/70-qx1050-headset-keymap.conf`; not `-plugin evdevkeyboard`, which would read
every keyboard twice). The method is kept as an example of finding the layer first.

1. **What the kernel emits.** Run `evtest` on the "Headset Jack" input device and press the
   button. The expected code is `KEY_MEDIA` (226): `sound/soc/qcom/common.c` in linux-pro1x
   maps jack button 0 to `KEY_MEDIA`, in the same function that maps buttons 2 and 3 to
   `KEY_VOLUMEUP` and `KEY_VOLUMEDOWN`, which do work. That line is upstream code, not ours.
   Some other Qualcomm machine drivers upstream (`sc7180.c`, `sc7280.c`, `sdm845.c`, `apq8016_sbc.c`) use
   `KEY_PLAYPAUSE` instead. If evtest shows nothing at all, the problem is in the kernel (jack
   detection or button thresholds); if it shows 226, the kernel is doing what upstream intends.
2. **Who reads the device.** Neither mce nor lipstick handles `KEY_MEDIA` or `KEY_PLAYPAUSE` by
   name in its source, so the key reaches apps through Qt's evdev keyboard handling in the
   compositor. Check that lipstick opens the "Headset Jack" device at all: `udevadm info` on
   its event node, look for `ID_INPUT_KEY` / `ID_INPUT_KEYBOARD`.
3. **What Qt translates it to.** Qt 5.6's evdev keyboard handler drops codes that are not in
   its keymap: the port already met this twice (KEY_FN, which is why the Fn key is mapped to
   KEY_RIGHTALT, and KEY_CAMERA, which is why `qx1050-camera-key` exists; see the README).
   On hybris ports the template ships a keymap: droid-hal-configs `configs/droid.kmap` is
   compiled to `/usr/share/qt5/keymaps/droid.qmap`, and its compositor environment starts
   lipstick with `-plugin evdevkeyboard:keymap=/usr/share/qt5/keymaps/droid.qmap`. In that
   keymap, keycode 226 (`KEY_MEDIA`) is mapped to `ToggleCallHangup`, not to a media key, and
   164 (`KEY_PLAYPAUSE`) to `MediaTogglePlayPause`. This port's
   `/var/lib/environment/compositor/droid-hal-device.conf` replaces the template's file and has
   no such keymap option. Check on the phone whether `droid.qmap` is installed and which keymap
   lipstick runs with, and what Qt's built-in default keymap does with 226.
4. **Only then choose.** Options are a userspace keymap (a qmap for the compositor; a udev
   hardware database remap is another idea, untested for a jack input device) or a one-line kernel change to
   `KEY_PLAYPAUSE`. The kernel change would be a device-local deviation from upstream that
   will not be upstreamed, so it is the last option. Also check what the call UI expects: on
   hybris the same button answers and ends calls.

## 4. Crash debugging

### What the port keeps after a crash

- **ramoops / pstore:** the board DT reserves 1 MiB at `0xffc00000` for ramoops (kernel commit
  "Add a ramoops region", patch 0075). Panic logs, the console and userspace `pmsg` messages
  survive a **warm** reboot in `/sys/fs/pstore`.
- **Hangs become panics:** `/etc/sysctl.d/90-qx1050-panic.conf` sets `kernel.panic = 10` and
  panics on hung tasks, soft lockups and hard lockups, so a silent hang turns into a log and a
  reboot 10 s later. Remove that file to get the old behaviour.
- **`qx1050-pstore-save`** (`/usr/bin/droid/qx1050-pstore-save.sh`, started by
  `qx1050-pstore-save.service` at boot) copies the pstore entries to
  **`/var/log/pstore/<YYYYmmdd-HHMMSS>/`** and then clears them from pstore. It keeps a record
  **only when the previous boot left a `dmesg-*` entry** (a real crash); otherwise it deletes the
  console record. Read the files with `less`; the `dmesg-ramoops-*` file has the panic and call
  trace.
- **Unclean journals:** `qx1050-journal-keep` moves journal files that journald set aside as
  uncleanly shut down (`*.journal~`) to **`/var/log/journal-unclean/`** (last ten kept). Read
  one with `journalctl --file /var/log/journal-unclean/<name>.journal`.

Limits (from the README): a **long press reset cuts the memory's power and loses the pstore
log**; let a hung phone reboot itself. Not covered: a task that oopsed and hangs while exiting,
and a hang without a blocked task.

### After a random crash or reboot, collect

1. `ls /var/log/pstore/` and the newest folder's files.
2. The previous boot's journal: `journalctl -b -1 --no-pager`. On kernels without the built-in
   PMIC RTC driver the clock starts at 1970 until network time arrives, which confuses
   `journalctl --list-boots` (the boots are listed out of order); pick the boot by its id
   rather than by `-1` (`journalctl -b <id>`), or read the file in `/var/log/journal-unclean/`.
3. `uname -r`, uptime of the crashed boot, what ran at the time, whether it was on a charger.
4. If you suspect suspend/resume: the last `PM: suspend entry` / `PM: suspend exit` lines
   before the end of the log, and the wakeup reason lines around them. Note whether the
   screen was off and how long the phone had been asleep.
5. Modem: a modem crash (subsystem restart) has been seen to reset the phone into 900e mode
   (`notes/modem-recovery-crash.md`); grep the log for `remoteproc` and `mpss`.

### Streaming the kernel log to a computer

A hang can stop the phone before the journal reaches the storage. Stream instead, from the
computer, unbuffered, straight into a file:

```sh
ssh -t defaultuser@192.168.215.16 "devel-su sh -c 'dmesg -w'" > pro1x-dmesg-$(date +%s).log
# or, if root login with a key is set up on your phone:
ssh root@192.168.215.16 'dmesg -w' > pro1x-dmesg-$(date +%s).log
```

`192.168.215.16` is the USB developer mode address since the droid-config of 2026-12-04 (older images:
SailfishOS's default `192.168.2.15`); use the Wi-Fi address otherwise.
Developer mode gives ssh as `defaultuser` with the password set in Settings; root is reached
with `devel-su`. Root login over ssh exists only where someone installed a key for it (the
image script can add one for a first-boot check and says to remove it before handing the
phone over). With `-t`, `devel-su` asks for the password on the terminal; the prompt ends up
in the log file's first lines. Reading `/var/log/pstore` and `dmesg` also needs root.
Do not put `grep` between ssh and the file without `--line-buffered`: a buffered pipe loses
the last lines, which are the ones you need. Filter the file afterwards.

## 5. Build and install

### Building

- **Port packages and patched middleware** are built with `mb2` in the SailfishOS Platform SDK
  against an aarch64 target. Two traps documented in the package READMEs: `mb2` builds in the
  tree and skips `%prep`, so patches are applied in the source tree, not only listed in the
  spec (`patches/ofono/README.md`, `packages/libcamera-qx1050/README.md`); and a target with
  snapshots picks up changes only in a new snapshot (`mb2 -t <target> --snapshot=<new name>
  build`). Each `patches/*/README.md` and `packages/*/README.md` names the base version,
  Release and build dependencies.
- **Kernel and boot image** (HADK repos): since 7.4.0-0.5.rc5 (2026-12-08) the kernel is built **on the build
  host, not in the SDK**: Linux 7.4 keeps only the Rust binder, which needs CONFIG_RUST (rustc, rust-src,
  bindgen) and in practice a clang/LLVM build; the SDK has neither. On the host: `build-kernel-host.sh
  <linux-pro1x commit>` in kernel-adaptation-qx1050 (`LLVM=1`, writes Image, Image.gz, DTB, stripped modules,
  config and `BUILD-INFO` with the toolchain versions into `linux-prebuilt/`). Then copy `linux-prebuilt/` into
  the SDK's kernel-adaptation-qx1050 tree and run `kernel-adaptation-simplified/helpers/build_packages.sh -k`
  there: `linux-prebuilt/Makefile` stands in for the kernel tree (every target a no-op, `modules_install`
  copies the staged modules), so the shared include packages the prebuilt kernel. The boot image package
  droid-hal-img-boot-qx1050 is built after it and packs **whatever kernel package is installed in the build
  target**.
- **Kernel outside the SDK:** `kernel/build-kernel.sh <tree> <out>` builds in a rootless podman
  container from `arm64 defconfig` plus `kernel/pro1x.fragment` and `kernel/sfos.fragment` and
  fails if a fragment line does not survive Kconfig. `scripts/build-bootimg.sh` makes a boot
  image from Image, DTB and initramfs (note: its default command line lacks the `audit=0` that
  the HADK boot image carries).
- **Release numbers:** raise `Release` in the spec for every new kernel build. The modules
  directory keeps the same name across builds, so the package version is what tells builds
  apart; with an unchanged version-release the target keeps the old kernel and the boot image
  silently packs it. After building, check that the kernel release inside the boot image
  matches the modules directory in the package.

### Installing a kernel

**Layout B, the prerelease bundles.** Published bundles:
[pro1x-k2-2026-11-29](https://github.com/moWerk/sailfishos-pro1x-mainline/releases/tag/pro1x-k2-2026-11-29),
[pro1x-k3-2026-11-30](https://github.com/moWerk/sailfishos-pro1x-mainline/releases/tag/pro1x-k3-2026-11-30),
[pro1x-k4-2026-12-02](https://github.com/moWerk/sailfishos-pro1x-mainline/releases/tag/pro1x-k4-2026-12-02)
(kernel 7.4.0-rc5, replaces k3; `install-k4.sh`, `check-k4.sh`, `rollback-k4.sh`)
and the add-on
[pro1x-nfc-2026-11-29](https://github.com/moWerk/sailfishos-pro1x-mainline/releases/tag/pro1x-nfc-2026-11-29).
Each is a tar with a `.sha256`; inside are `install-*.sh`, `check-*.sh`, `rollback-*.sh` and
`SHA256SUMS`. What `install-k3.sh` does, in order: refuses to run unless the device tree says
`fxtec,pro1x`; checks every file against `SHA256SUMS`; takes the slot from
`androidboot.slot_suffix` and refuses anything but `boot_a`/`boot_b`; backs up the boot
partition and every config file it will replace to `/home/defaultuser/k3-backup/`; unpacks the
modules into their **own** directory (`7.3.0-qx1050-3`, so the old kernel keeps its modules)
and stops if `depmod` fails; installs the config files and the RPMs it carries and stops
before flashing if `rpm` fails; writes the boot image and **verifies it** by comparing the
checksum of the partition's first N bytes with the image; prints a final `OK` line. Do not
reboot without that line. Then run `check-k3.sh` (read only). Copy
`k3-backup/boot-before.img` to the computer before rebooting. The NFC bundle needs k2 or k3
and network access (it installs nfcd from Jolla's repositories).

**Layout C, the HADK packages.**

1. Back up `boot_<slot>` and copy it off the phone; copy `/lib/modules/$(uname -r)` aside if the
   new kernel has the same release name.
2. Install kernel-adaptation and img-boot **in one rpm transaction** (`rpm -Uvh <both>`): both
   packages have owned the same module file, so installing them one after the other can fail.
   **Check rpm's exit code** directly; do not pipe it through `tail`, which hides the failure.
3. The img-boot package places a boot image on the root filesystem; find it with
   `rpm -ql` on that package. Unsure: whether its scheduled flash at the next boot works on
   this port; in testing it did not, so write the image by hand:
   `dd if=<image> of=/dev/disk/by-partlabel/boot_<slot> bs=1M conv=fsync`.
4. Verify before rebooting:

   ```sh
   n=$(stat -c %s <image>)
   head -c $n /dev/disk/by-partlabel/boot_<slot> | md5sum; md5sum < <image>
   ```

   The two sums must match.
5. Reboot, then a health check: `uname -r`, `systemctl --failed`, Wi-Fi address, modem
   powered and online, `pactl list short sinks` as the user.

**Layout A:** `scripts/sfos-kernel-install.sh <dir>` (needs `/mnt/nixos`; writes the kernel to
the NixOS boot directory and arms one SailfishOS boot through `sfos-boot-once.sh`; never writes
`boot_a`). Historical.

### The scripts in `scripts/`

| Script | Layout | What it does, safety checks |
|---|---|---|
| `repos.sh`, `stage1-base.sh`, `stage2-device.sh` | A | build a rootfs tarball with zypper in an aarch64 SDK target container; stage 2 does the kickstart `%post` work, adds modules, firmware and the sparse tree |
| `install-on-nixos.sh` | A | as root on the phone's NixOS: unpacks the rootfs into `/sfos/rootfs`, sets file capabilities; writes only inside the existing ext4 |
| `sfos-boot-once.sh` | A | arms one SailfishOS boot in U-Boot's extlinux; keeps the NixOS file and refuses to arm twice |
| `sfos-kernel-install.sh`, `sfos-kernel-install-from-nixos.sh` | A | install Image, DTB and modules.tar into the dual-boot layout; keep a same-version modules directory as `.prev` |
| `fetch-*.sh` | A/B | fetch build outputs or firmware to the build host; the last only reads from a phone |
| `build-initramfs.sh` | A/B | busybox initramfs with the boot splash; `INIT=initramfs/init-lvm` for the LVM layout |
| `build-bootimg.sh` | A/B | ABL boot image (header v0, Image.gz + DTB) |
| `image-rootfs.sh` | B | a clean root pinned to a tested package list, in the SDK target container; vendor firmware is an input that is never public |
| `make-flashable-image.sh` | B | needs root (loop and device-mapper): LVM volume group `sailfish` (root, home) as one sparse image, round-trip checked, plus `md5.lst` and a copy of the flash script |
| `flash-pro1x-sfos.sh` | B | **erases userdata**. Checks `md5.lst`, `product: bengal`, unlocked bootloader, image fits userdata, asks for `yes`; refuses persist/modemst/fsg/fsc in its flash wrapper; with `PREPARE=<vbmeta>` also flashes vbmeta_a with verification off and erases dtbo_a (once, coming from Android or hybris) |
| `packages/kernel-qx1050/flash-bootimg.sh` | B (draft) | the kernel update RPM's flash step (`packages/kernel-qx1050/README.md`): finds the running slot from `androidboot.slot_suffix`, checks the boot image magic and that it fits, keeps the old image as `/boot/sfos-boot.prev.img`, writes `boot<slot>`. Runs from preinit or by hand; the package is a draft |
| `gnss-*.sh`, `qmi-loc-*.py`, `modem-bootcount.sh` | any | GNSS and modem diagnostics; print no coordinates |

## 6. Where the state is (as of 2026-12-03; newer: the README changelog, 2026-12-09)

- **Kernel branches** in linux-pro1x:
  - **`sfos-7.4`** (tip 7d6f2ea0dc90): the series rebased onto v7.4-rc5 (58 commits clean, 7
    adapted, 8 dropped: seven are upstream in 7.4, the cpuidle late initcall has no job left
    there), plus a camss follow-up and the headphone PA fix below. Packaged on the `k7.4`
    branch of kernel-adaptation-qx1050 as 7.4.0 Release 0.2.rc5, with `VIDEO_QCOM_IRIS` off
    (7.4's iris claims `qcom,qcm2290-venus`); the C binder driver is gone in 7.4 (nothing on the
    image uses it; it matters only for Waydroid). Runs on the author's phone since 2026-12-02:
    no failed units, modem, IMS, Wi-Fi, USB, venus, CPU idle states, a headset call and playback
    after it. Not yet re-measured: sleep current and vmin. 7.4 is a release candidate.
  - `sfos-7.3-k6` (tip d8ae75bb5): v7.3.6 based (`7.3.6-qx1050`), the k5 fixes plus the IMX582
    CSI-2 pixel rate, the MDSS AHB clock, QUSB2 tuning, the DSI wait skip, CCI SCL clock
    stretching; kernel-adaptation-qx1050 branch `k6`, Release 6. `sfos-7.3-k5` (c0625fdbf) is
    its base, branch `k5`, Release 5; no bundle was published for either.
  - `sfos-7.3` (tip e50e0ddd4; the k3 bundle was built at 20eba939c): the 7.3.0 line.
  - The headphone PA fix (`7d6f2ea0dc90` on 7.4; `d8ae75bb5` and `e50e0ddd4` on the 7.3
    branches, not run there): the pop fix switched the wcd937x HPH amplifiers from
    `mute_stream` without tracking their state; 7.4 mutes a stream more than once, the class-H
    counts went below zero and every output stayed silent after a call until a reboot.
  - The 7.3.0 based kernels (k2, k3) carry the UFS deadlock between clock scaling and device
    commands (hung-task panic), fixed upstream in 7.3.6 and 7.4: the probable cause of their
    random freezes.
- **k4** bundle (pro1x-k4-2026-12-02, published as a prerelease, replaces k3): kernel
  7.4.0-rc5, QtMultimedia Release 21, the template's screen rotation default (the virtual
  keyboard fix, found by dodoradio), `60-multimedia.conf` removed. Its kernel and QtMultimedia
  run on the author's phone; the bundle itself is not yet installed in this form.
- **k2** (`sfos-7.3` at d6220747a): CPU cooling maps (thermal throttling), the PMIC RTC built
  in (right clock from boot), `audit=0`, vibration fix, USB file transfer (MTP), the boot no
  longer waits for Wi-Fi.
- **k3** (k2 plus): headset microphone routed to the right SoundWire input (`ef97f2b55`), no
  headphone pop at stream start and stop (`20eba939c`, the HPH amplifiers switched inside the
  SoundWire stream, after Jonathan Marek's series for wcd938x/wcd939x), the voice call helper
  0.1-11 (headset mic in calls), QtMultimedia release 19 (Jolla's playbin3 change: internet
  radio no longer stutters).
- **Since k3, kernel (`sfos-7.3-k5`, carried into 7.4):** merge of v7.3.6; upstream fixes
  picked from 7.4: GPU devfreq idle timestamp, msm scheduler priority inversion, q6asm PCM
  positions reset at prepare, q6dsp-lpass-clocks driver data; WCN3950 Bluetooth debug logging
  off; wcd937x SoundWire port switches per channel (own port of the wcd939x fix); Wi-Fi DT
  `firmware-name = "qrb4210"` (board firmware metadata that carries the channel info);
  upstream's qrtr HELLO change reverted for now, keeping the port's own fix until it is tested
  over a series of cold boots.
- **Since k3, userspace:** ofono Release 2 (upstream security fixes from 2.14 to 2.17, patches
  0023 to 0034, and the emergency number export 0035), Release 3 (0036, a registered LTE
  modem counts as attached) and Release 4 (upstream qmimodem fixes); libcamera 31 (0029 stale
  completion handler in libcamerasrc, 0030 pending controls such as autofocus triggers, focus
  windows and exposure compensation are no longer dropped (kabouik's fix), 0028 the far-focus
  autofocus patch); droid-config-qx1050 drops the hybris template's `60-multimedia.conf` (its
  camerabin settings were meant for droidcamsrc; without it the viewfinder is smoother and
  video runs at 25 to 30 fps instead of about 15) and the template's ofono `noplugin.conf`,
  switches Wi-Fi power save off while the display is on (`qx1050-displayqos`; router round
  trip about 18 -> 2 ms) and keeps the template's portrait screen rotation default (without
  it the virtual keyboard covered half the screen).
- **Camera:** libcamera 0.8.0 (`patches/libcamera-0.8/`, Release 7.qx1050) on the author's
  phone since 2026-12-01: zero-copy GPU import over the CAMSS PIX node (the RDI node ignores
  the requested line stride; the simple pipeline left `planesCount` at 0), debayer 19.1
  instead of 26.0 ms per frame at 1440x1080, the full 12 MP mode over PIX with the IMX582's
  CSI-2 pixel rate, a frame duration fix. In the camera app since 2026-12-02 with QtMultimedia
  Release 21 (0019 Jolla's reopen fix, 0020 the 0.8 location names "Front"/"Back"): main
  camera at start, switching works.
- **Open, worth contributing to:**
  - Autofocus is slow and sometimes drifts away from focus.
  - Exposure on 0.8 is tuned the upstream way (luminance target 0.2, derived, not yet measured
    on a chart); 12 MP photo and video in the camera app on 0.8 not yet checked.
  - One camera part misses its probe (-110) at random, still on 7.4; the retry timer binds it
    40 s after boot, which can be after the camera app has started.
  - Video recording uses the built-in microphone with a headset plugged in.
  - The headset play/pause button (section 3).
  - ofono: Jolla's emergency location plugin still does not load (needs more of Jolla's ofono
    API); check data attach after a GSM/LTE change on Release 3 or 4.
  - A modem crash can reset the phone into 900e mode (`notes/modem-recovery-crash.md`).
  - Bluetooth sometimes fails to start at boot (error -84); the WCN3950 is not fully powered off when Bluetooth is off.
  - Fingerprint: match rate, the sensor interrupt (the daemon polls).
  - Sleep current and vmin on 7.3.6 and 7.4 (`notes/sleep.md` has the 7.3.0 figures).
  - The README's own "Not done yet" row.

## 7. Contributing back

- **Small, focused commits**, one change each. In the message say what was wrong, the
  evidence (the evtest line, the dmesg error, the measured number), and what you changed.
- **Say what you tested, on which kernel bundle or release** (`uname -r`, the bundle tag, the
  package versions) and how. "Builds" is not "tested".
- Open an issue or a pull request on the repository that owns the file (section 1). Kernel
  changes go to linux-pro1x, configuration to droid-config-qx1050, middleware patches and own
  packages to this repository.
- Patches for middleware go into `patches/<package>/` with the next number and a line in that
  folder's README; bump the spec's Release.
- **LLM disclosure:** the commits in these repositories end with two lines, `Disclosure:` and
  `LLMGD:`, which state how much of the change a model wrote and how it was checked (spec:
  [github.com/moWerk/llmgd-specs](https://github.com/moWerk/llmgd-specs); see `git log` for
  examples). If an agent wrote your change, add them, or at least say so plainly in the
  message.
- Credit other people's work by name (the README has a Credits section); keep the original
  author on commits you take unchanged.

## 8. For reviewers

This is a prototype made with LLM assistance, driven and tested on the device by its author.
It is meant to be **read and rewritten** by people with porting and upstreaming experience,
not merged as is. Every decision is written down in `notes/`, the READMEs or the commit
messages; where something was guessed, the file says so.

Where the parts are that cannot go upstream as they are:

- `kernel/HANDOVER.md` labels each kernel patch **upstream**, **upstreamable** (with what is
  missing), **SFOS-only** or **out-of-tree**. The `pro1x-*` base patches come from nyymi609's
  NixOS port as plain diffs without sign-offs; sending them needs the original author.
- SailfishOS-only device tree changes: the keyboard slide switch inverted for mce, the Fn key
  as KEY_RIGHTALT for Qt 5.6. The real fix for both is in userspace.
- Out-of-tree drivers: the battery estimate and charger input limit (`pro1x-adc-battery`,
  `pro1x-charger-icl`), the keyboard matrix (`pro1x-aw9523-kbd`), the AW87339 amplifiers,
  q6voice (Stephan Gerhold's series), the QSEECOM TEE driver (Bartosz Wróbel's) behind the
  fingerprint support, the RT proxy audio ports for Bluetooth calls.
- Userspace: ofono is swapped for a 2.12 base with a QRTR slot driver instead of Jolla's ofono;
  PulseAudio comes from a community build; libcamera and qtmultimedia carry long patch series.
  `notes/upstream.md` lists what should go back to which project.
- Firmware is not redistributable in part; the image tooling takes it from the phone.
