# qt5-qtmultimedia for the Pro1-X (Release 21)

Base: mlehtima/qtmultimedia branch `v4l` at c98eb6d0 (Jolla's `mer-5.6` with V4L2 changes;
the source of nemo:devel:hw:native-common's qtmultimedia), packaged as `5.6.2+v4l`. The patches
below are applied in the tree, with the spec's Release raised for each build.

| Patch | What |
|---|---|
| 0001 | camerabin: ignore source caps without a size (libcamerasrc), fall back to camerabin's |
| 0002 | camerabin: enumerate libcamera cameras with position and orientation, select by camera-name |
| 0003 | gsttools: drop a frame the GUI thread misses instead of failing the stream |
| 0004 | camerabin: read the camera source's initial ready-for-capture |
| 0005 | camerabin: take libcamerasrc sizes from the libcamera device provider |
| 0006 | gsttools: libcamera Rotation is already QCameraInfo::orientation |
| 0007 | VideoOutput: rotate camera frames by the camera orientation (default renderer), Release 8 |
| 0008 | VideoOutput: mirror front cameras in the default renderer, Release 9 |
| 0009 | VideoOutput: rotate mirrored front cameras the other way, Release 10 |
| 0010 | camerabin: flash and video light through an LED class device, Release 11 |
| 0011 | camerabin: flash LED through its V4L2 flash subdevice first, Release 12 |
| 0012 | camerabin: tap to focus, ISO and exposure compensation on libcamerasrc, Release 13 |
| 0013 | camerabin: libcamerasrc follows the focus mode, Release 14 |
| 0014 | camerabin: small viewfinder with libcamerasrc, photo at full size, Release 15 |
| 0015 | mediaplayer: turn videos by their image-orientation tag, Release 16 |
| 0016 | camerabin: imageExposed without photo-capture-start (shutter sound, capture animation), Release 17 |
| 0017 | camerabin: offer viewfinder sizes inside libcamera's size ranges, Release 18 |
| 0018 | playbin3 and adaptive stream changes (Andrew Branson, Jolla, JB#21820): internet radio no longer stutters, Release 19 |
| 0019 | camera: avoid reopening while waiting for resources (Andrew Branson, Jolla, JB#64203): one lens click at camera start instead of several, Release 20 (built, not installed on its own) |
| 0020 | camerabin: accept the libcamera 0.8 location names ("Front"/"Back" besides "CameraLocationFront"/"CameraLocationBack"), Release 21 |

0001-0006 came with the releases before 8. 0001-0017 and 0020 are this port's; 0018 and 0019
are Jolla's, taken from their tree.

**Release 21** (0019 and 0020) runs on the author's phone since 2026-12-02 with libcamera
0.8.0-7 on kernel 7.4.0-rc5: the camera app starts on the main camera, switching to the front
camera works, one lens click at start. Release 21 is in the pro1x-k4-2026-12-02 bundle.

## Release 23/24 (2026-12-08): rotated videos on the GPU, no per-frame log spam

- 0021: VideoOutput turns player videos by their image-orientation tag (phone recordings, rotate-90/270)
  through the source transform 0007 added for cameras, i.e. when drawing on the GPU. The playbin video filter of
  0015 (videoconvert ! videoflip, every frame on the CPU after software decoding) is gone. Dodo reported rotated
  phone videos dropping to a few fps after minutes; measured on the Pro1-X with a rotated 1080p30 video (QML
  MediaPlayer + VideoOutput via qmlscene, screen locked so without drawing): load 17-20 % -> 14 %, big cores
  2016 -> 1400-1600 MHz, 42 -> 39 C; the picture comes out portrait (contentRect 1080x2160). Not yet watched in
  the Gallery.
- 0022: the playbin3 resolution probe (JB#21820, 0018) read both the event and the buffer of every probe
  call; the wrong accessor logged a GStreamer-CRITICAL for every frame (hundreds per second, journald rate
  limit). It now checks the probe type: 0 criticals. Jolla fixed the same independently in
  sailfishos/qtmultimedia PR #10 (merged into mer-5.6 on 2026-12-02, 6a0643304bbe, by bigbob-fun; checks
  GST_PAD_PROBE_TYPE_EVENT_DOWNSTREAM, the probe only sees downstream data, so the two are equivalent). Drop
  0022 when this series is rebased onto Jolla's mer-5.6.
- 0023 (Release 24): the tag's rotation is clockwise, the source transform counts the other way: release 23
  played portrait videos upside down. Tested by the author in the Gallery: a portrait phone video plays upright
  and smooth (45 s and more, before it dropped to a few fps after minutes); a new portrait recording also plays
  upright in the camera app's viewer.

