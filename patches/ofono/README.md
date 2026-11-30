# ofono: slot driver for the QRTR modem

`0019-qrtrqmi-add-slot-driver.patch` goes on top of the sailfishos-native/ofono patch series
(github.com/sailfishos-native/ofono, commit 4c79652 "Update to 2.12", the state the
dontbeevil OBS ofono 2.12.0+git1 on the phone was built from). Applies unchanged on 2.13 too.

Without it ofono drives the modem (SIM present, registered) but org.nemomobile.ofono.ModemManager
lists no modems, so Settings shows no SIM and connman/commhistoryd see no modem.

What it does, modelled on patch 0010 (gobi slot support) but without the global modem pointer
and the one-shot SIM sampling: registers a slot driver on probe, adds one slot when DMS GET_IDS
answers (IMEI, placeholder if the modem gives none), and follows the SIM atom through
ofono_watch, so an absent SIM ends up ABSENT instead of keeping the manager unready.

Build: sailfishos-native/ofono at 4c79652, submodule upstream at 2.12, all rpm/*.patch applied
in-tree (mb2 skips %prep), spec Version 2.12.0+git2, Patch18 added. Needs ell-devel 0.70 from
the dontbeevil OBS in the target.

## Device result 2026-10-26 23:15 (7.3.0-qx1050)

- Works: ModemManager lists /qrtrsoc_0 (available, enabled, default voice + data), present SIM,
  ready; Settings shows the mobile network page; connman has a Cellular technology and service.
- Missing: the Settings SIM tab (not investigated yet).
- Mobile data fails before any APN matters: ofono logs `Failed to bind MUX` for all three
  premux contexts (rmnet_data0-2, mux 1-3), so the gprs atom has no context driver ("Can't assign
  context to driver for APN", connman connect -> NotImplemented). APN stays empty
  ("Duplicate detected for 26202, spn: freenet").
- qmicli 1.34 against the modem (MPSS.HA.1.1-00140, 2021): WDS BIND_MUX_DATA_PORT with
  client-type (TLV 0x13, which ofono always sends) -> InvalidArgument; without it -> Internal,
  for every endpoint type/iface/mux tried. WDA GET_DATA_FORMAT -> InvalidArgument for every
  endpoint. Next: find how this firmware expects the data path (ModemManager logs from the
  NixOS side, or the vendor Android rmnet/IPA setup) before changing ofono.

## 0020: IPA data path (mobile data works, 2026-10-27)

`0020-qrtrqmi-ipa-data-path.patch` goes on top of 0019 (spec Version 2.12.0+git4, Patch19).
The sequence was taken from ModemManager 1.24.2 connecting on the same phone and firmware
(NixOS side, debug log): on the embedded bus, before the first bearer,

1. DPM OPEN_PORT (service 47, 0x0020), hardware data port {embedded, iface 1, rx = ipa
   `modem/tx_endpoint_id`, tx = ipa `modem/rx_endpoint_id`} (1 and 9 here). Without it every
   WDS bind fails.
2. WDA SET_DATA_FORMAT: raw-ip, UL/DL aggregation **QMAPv4** when the ipa driver reports
   `feature/rx_offload` MAPv4 (plain QMAP otherwise), DL max 32 datagrams / 32768 bytes,
   endpoint {embedded, 1}. With plain QMAP uplink packets leave but no downlink ever arrives,
   and once QMAP is set the modem keeps it until it restarts.
3. WDS BIND_MUX_DATA_PORT without the client-type TLV 0x13 on embedded endpoints (the
   firmware answers InvalidArgument to it); gprs-context.c change.

The rmnet links need the MAPv4 checksum flags (ingress and egress). iproute2 has no rmnet flags
option; `qx1050-modem-prep.sh` creates them with `qmicli --link-add ... flags=`.

Result on a clean boot (7.3.0-qx1050, freenet on 26202, APN web.vodafone.de from provisioning):
context active, modem reports qmapv4/qmapv4, ping 3/3 at ~40 ms, HTTPS 200 in 0.5 s.
Not checked yet: the Settings mobile data toggle and the browser with Wi-Fi off, IPv6, and
restarting ofono without a modem restart.

## 0021: register for call notifications (2026-10-30)

`0021-qmimodem-voicecall-register-for-call-notifications.patch`: ofono's QMI voice driver never
sent VOICE INDICATION REGISTER, and this modem (with its carrier MCFG) sends ALL CALL STATUS only to
registered clients. Incoming calls reached the modem (CSFB to 2G, a registered raw QMI client saw
SETUP/INCOMING/END) but never ofono. With the registration (TLV 0x13 call notification events)
calls ring awake and from suspend. Built as ofono 2.12.0+git4-2 from src/ofono-212 (patch applied
in the tree, Release 2).

## 0022: modem profile for the APN, IPv6 fix, call end reasons (2026-11-13)

`0022-qmimodem-gprs-context-modem-profile-for-the-APN-fix-IPv6.patch` on top of 0021 (spec
Version 2.12.0+git5, Release 1, Patch20 = 0021, Patch21 = 0022; built in the 5.1.0.11 target).

- **IPv6 fix (upstream bug):** `qmi_activate_primary` passed the PDP type (IPv4 0, IPv6 2,
  IPv4v6 3) to `start_network`, which takes the IP support type (IPv4 0, IPv6 1, IPv4v6 2). An
  `ipv6` context started both families; an `dual` context failed at once ("Operation failed",
  the 2026-11-12 IPv6 test). Already fixed upstream after 2.12 (ofono.git 3dce963
  "qmimodem: gprs-context: Fix non-default bearer activation", 2024-11-21): drop this part when
  the base moves past it.
- **Modem profile:** before START NETWORK the driver lists the modem's 3GPP profiles and, when
  one has the context's APN, sends its index (TLV 0x31) and leaves the authentication to the
  profile unless credentials are set. The IMS PDN is granted only with it (without: CallFailed,
  call manager reason 231). Contexts whose APN matches no stored profile start as before.
- **Call end reasons** are logged when START NETWORK fails.
- Upstream status (checked 2026-11-17 against ofono.git master): neither the stored profile
  index nor the call end reasons exist there; both are upstream candidates (read-back first).

Device result (2.12.0+git5-1, Vodafone DE): mobile data back at once after the restart; an
`ims` context (APN ims, ipv6) activates with an address on rmnet_data1, the internet context
stays up; `qx1050-imsd` brings it up on the modem's request (notes/volte.md).

## Release 2 (2026-11-30): security fixes and one Jolla export

0023-0034: the upstream security and bounds-check fixes from ofono 2.14 to 2.17 (CVE-2024-7543/7544/
7546/7547, SMS/STK/USSD buffer checks, qmi sms out-of-bounds read, gdbus double free), unchanged
upstream commits in upstream order. Stock SailfishOS's ofono 1.29 carries Jolla's backport of them;
our 2.12 lacked them. 0035 exports ofono_voicecall_is_emergency_number() as Jolla's ofono does.
That alone does not make Jolla's AML plugin load: it also needs ofono_dbg, ofono_devinfo_get_serial,
ofono_modem_get_devinfo, ofono_phone_number_to_string and the voicecall filter API, which 2.12 lacks.

Build: the patches are applied in the tree (mb2 skips %prep), spec Release 2, Patch22-Patch34. The
fxtec-qx1050 target needed libwspcodec-devel, mobile-broadband-provider-info(-devel), rpm-devel,
systemd-devel, dbus-glib-devel, libdbusaccess-devel, libdbuslogserver-dbus-devel, libglibutil-devel,
ell/ell-devel 0.70 (dontbeevil OBS) and a sanitised linux/qrtr.h (__packed -> __attribute__((packed))),
then `mb2 -t fxtec-qx1050-aarch64 --snapshot=<new name> build` (a target with snapshots only picks up
changes in a new snapshot).

## Release 3 (2026-11-30): a registered LTE modem counts as attached

0036 is Michał Szczepaniak's "gprs: treat a registered LTE modem as attached" (VerdandiTeam/
ofono-upstream aa11d51a, 2026-11-17), unchanged. Without it, Attached stayed false after an ofono
restart (and, as the survey found, after a GSM/LTE change) while the modem was registered on LTE:
qx1050-imsd's IMS context failed with NotAttached and VoLTE was gone (seen 2026-11-30 13:24-13:26 on
release 2). With release 3 the IMS connection came up again at 13:28:57.

## Release 4 (2026-12-01): upstream qmimodem fixes since 2.12

0037-0044 are unchanged upstream ofono commits (2.14 to 2.18), in upstream order:

- 0037 ad2de57c "qmi: sms: Implement message ack", 0038 d5066b09 "Change SMS storage type to UIM":
  the network expects an ack for "transfer route" messages; without it a message may come again.
- 0039 2f6f9dd2 "qmi: netreg: Fix RAT detection" (wrong technology when the modem lists more than
  one radio interface).
- 0040-0043 030c5452, ffa3216f, c5496b67, e58e5473: SIM LockedPins, LockPin and ChangePin for
  qmimodem (the Settings PIN controls had no backend).
- 0044 b1f810f2 "radio-settings: Do not unconditionally try to enable unsupported modes".

Build: applied in the tree, spec Release 4, Patch36-Patch43, new snapshot.

Device result (2.12.0+git5-4, Vodafone DE, 7.3.6-qx1050): after install the modem stays online,
registered on LTE and attached; the IMS context comes back through qx1050-imsd within 1.5 minutes,
as after any ofono restart (the first IMS start after a restart fails with reason 231 and imsd
retries). SimManager reports LockedPins (empty on an unlocked SIM). Not tested yet: SMS receive
and send with the new ack and UIM storage, the PIN lock and change in Settings.
