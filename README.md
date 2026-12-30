# Echo Show 15 (2nd gen, `cypress`) — U-Boot fastboot root for PS75751.7860N

Experimental root for the **Echo Show 15 (2nd gen, 2024)**, model label
**CP38RE** (`ro.product.device=cypress`, `ro.product.model=AEOCY`,
codename `cypress`), Fire OS 7.0 / Android 9, build **PS75751.7860N**
(`0037146768516`), kernel **5.4.125-ab15**.

It uses a heap over-read/overflow in the U-Boot fastboot gadget to run U-Boot
commands, then writes a small root hook to the raw ext4 `/product` partition.
`/system` and `/vendor` are left untouched (dm-verity stays on).

> [!WARNING]
> **Experimental, for one firmware build only.** Tested on Echo Show 15 2nd
> gen units whose bootloader is effectively locked: fastboot reports
> `secure: yes`, `unlocked: yes` (misleading) and `unlock_status: 0`, and
> normal `flash`/`erase`/`oem` commands return `FAIL blocked command`. The
> exploit works because `store write` through U-Boot's `run_command` bypasses
> that command gate. Other builds and newer OTAs are untested. A wrong image
> or a half-written partition can brick the Echo; keep the stock product image
> and a recovery path. No warranty. Do not let the Echo update before rooting
> — keep it off Wi-Fi / do not sign in with an Amazon account until the
> install is done.

## What it does

1. **U-Boot fastboot bug.** The fastboot function driver's
   `CLEAR_FEATURE(ENDPOINT_HALT)` handler returns `ctrl->wLength` as the
   transfer length without clamping it to the 4 KiB ep0 buffer
   (`USB_BUFSIZ`). `composite_setup()` queues the shared 4096-byte request
   buffer for up to 65535 bytes:
   - `0xC2` (IN) → 64 KiB heap over-read, leaking `usb_configuration` and the
     `f_fastboot` pointers;
   - `0x42` (OUT) → heap overflow past the same buffer.
   By patching `usb_configuration.descriptors` we get arbitrary read through
   `GET_DESCRIPTOR(CONFIGURATION)`, and by patching
   `usb_configuration.interface[0]` to a fake `usb_function` whose `setup`
   pointer is U-Boot's `run_command`, a vendor request (`0xC1`) executes
   arbitrary U-Boot commands. `store write` writes our product image.
   Details, offsets and the exact request bytes: [`docs/vulnerability.md`](docs/vulnerability.md).
2. **Persistent root on `/product`.** `/product` is a 12 MiB ext4 partition
   (`0xc00000`) without dm-verity, and Android init parses
   `/product/etc/init/*.rc`. Our image adds:
   - `/etc/init/zlock.rc` — loads `ghost_grant.ko` at `on fs`, keeps USB adb
     working, starts `root_service.sh`, and closes the Wi-Fi adb port again
     once booted;
   - `/etc/init/ghost_grant.ko` — clears `selinux_state.enforcing` and updates
     the SELinux status page so SELinux is permissive after every boot
     ([`docs/selinux.md`](docs/selinux.md));
   - `/etc/init/root_service.sh` — uid-0 shell-domain service with a file-based
     root command trigger over adb (`/data/local/tmp/ghost/rootcmd.sh`);
     optionally imports an `adbkey.pub` baked into the payload.
3. **Home Assistant satellite (optional).** With the
   [`echo-dot-assist`](https://github.com/Gamer92000/echo-dot-assist) cypress
   port (`devices/cypress/`, experimental manual install), `hassmic` runs as
   `system` in the shell domain, Pryon wake word and OpenSL ES capture work,
   and Kiosk Satellite shows a Home Assistant dashboard. Verified on one unit:
   hassmic adopted by Home Assistant, self-test passed, screen UI up,
   Kiosk Satellite dashboard running; spoken wake→Assist→TTS round-trip was
   not yet tested.

## Tested device

| | |
|---|---|
| Model | Echo Show 15 (2nd gen, 2024), label `CP38RE`, `ro.product.model=AEOCY` |
| Codename | `cypress` |
| Fire OS | 7.0 / Android 9 (SDK 28), 32-bit ARM userland, Amlogic |
| Build | `PS75751.7860N` / `0037146768516` |
| Kernel | `5.4.125-ab15` |
| U-Boot | `01.01.250805.194532` |
| Fastboot | `18d1:4ee7`; `getvar`: `secure: yes`, `unlocked: yes`, `unlock_status: 0`; normal `flash`/`erase`/`oem` return `FAIL blocked command`; `store write` works |
| Partitions | `/product` 12 MiB raw ext4 (no verity); `/system`, `/vendor` dm-verity |

Pinned OTA: `update-kindle-cypress-PS75751_user_7860_0037146768516.bin`,
sha256 `ba8e34e54ec3d58cbb0fb162057982a94d6ed8b4fba591e80583ebde6c52aced`.
Stock `product.img` extracted from it (12,582,912 bytes), sha256
`94a7e94af5693e6e05ad5a951e1e91ecf19fc4f5861ed42fcae9107b8ee5d8fc`.

## Independent confirmation (2026-12-30)

**starman2k01**, author of the GhostLock root for this Echo
([echo-show-15-ghostlock](https://github.com/starman2k01/echo-show-15-ghostlock)),
independently reproduced this fastboot exploit on an Echo Show 15 2nd gen on
PS75751.7809N (kernel `5.4.125-ab7`) and reported:

- Normal fastboot `flash`/`erase`/`oem` commands were blocked, but `store
  write` through `run_command` still worked: it restored the stock 32 MiB boot
  partition (hash-verified and read back) and **unbricked the Echo** without
  disassembly.
- His units report `secure: yes`, `unlocked: yes` and `unlock_status: 0`;
  every normal fastboot write command (`flash`, `erase`, `oem`, `fastboot
  boot`, `flashing unlock`) returns `FAIL blocked command`. The bootloader is
  locked despite `unlocked: yes`; the U-Boot `store write` path bypasses that
  command gate.
- The signed U-Boot image on his 7809N unit was byte-identical to 7860N's, so
  `run_command`, the leak offsets and the scratch addresses matched; the leak
  layout check (`0xdff32a59` at offset `0x1040`, `descriptors == 0`) passed.
- A cold boot with **Volume Down held** was required; `adb reboot bootloader`
  gave the different heap layout and the safety check refused it.
- On Windows, a libusb port needs the **UsbDk** backend
  (`LIBUSB_OPTION_USE_USBDK`); the trigger helper sometimes reported `-1`
  while the command still executed. The `uurb`/`uctlreq` helpers in this
  repository use Linux usbfs, so Linux is the tested path.
- `ghost_grant.ko` is built for the 7860N kernel (`5.4.125-ab15`); a 7809N
  kernel (`5.4.125-ab7`) would need its own offsets. Recovering stock boot
  moved his unit to PS75751.7860N, where the payload here matches; he is back
  to durable root there.

He also tried **bootroot** (custom boot image / initramfs) and it does not
work on this device:
- A 4-byte change in the kernel inside `boot.img` (`/init` → `/sh`) made the
  device hang at the Amazon logo **before the kernel started** — the `vbmeta`
  digest no longer matched. That was the soft-brick recovered with `store
  write`.
- `boot` and `vbmeta` are both covered by Amazon's signed AVB chain. Editing
  `boot` requires re-signing `vbmeta`, which needs Amazon's key we do not have.
- `store write` can write raw `boot`/`vbmeta` partitions, but it cannot make
  the bootloader trust an unsigned image. Do not try bootroot/LineageOS; the
  `/product` hook is the supported route.

Thank you to starman2k01 for testing this, confirming the fastboot path,
the locked bootloader/AVB facts and sharing the unbrick notes.

## Layout

```
README.md
CREDITS.md, LICENSE (GPL-3.0)
docs/vulnerability.md   root cause + exploitation details
docs/selinux.md         ghost_grant.ko offsets, policy notes, module build
docs/recovery.md        flashing / recovery notes
payload/
  zlock.rc              /product/etc/init/zlock.rc
  root_service.sh       /product/etc/init/root_service.sh
  ghost_grant.ko        prebuilt module for 5.4.125-ab15 (sha256 35204a52…)
  sepolicy.rules        optional Magisk rules for the echo-dot-assist port
module/
  ghost_grant.c         module source (GPL)
  Makefile
tools/
  cypress_fastboot.py   exploit + flash CLI
  uurb.c, uctlreq.c     raw USB control helpers (built by `make -C tools`)
  extract_product.py    OTA .bin → stock product.img (needs brotli)
  make_product_image.py stock product.img + payload → product_mod.img (debugfs)
  make_policy.sh        optional: patch stock precompiled_sepolicy with Magisk
udev/51-echo-cypress.rules
```

## Requirements

- Linux PC with Python 3, `pyusb` (`python3-usb` or `pip install pyusb`),
  `cc`/`make`, `e2fsprogs` (`debugfs`), `brotli` (to extract the stock image),
  and `adb`/`fastboot` for normal device access. The bundled `uurb`/`uctlreq`
  helpers use Linux usbfs; on Windows a libusb port needs the UsbDk backend
  (`LIBUSB_OPTION_USE_USBDK`, see the independent confirmation above). Linux
  is the tested path.
- USB data cable. udev rule: `sudo cp udev/51-echo-cypress.rules /etc/udev/rules.d/`
  then `sudo udevadm control --reload-rules && sudo udevadm trigger`.
- The Echo in **U-Boot fastboot mode** (`lsusb` shows `18d1:4ee7`). On the
  tested unit, power it off and hold the **Volume Down (minus)** button while
  powering it on until `18d1:4ee7` appears (a rubber band works). The script
  checks the leak label `0xdff32a59` at offset `0x1040` and refuses otherwise:
  `adb reboot bootloader` also enters fastboot on this build, but with a
  **different U-Boot heap layout**, so the offsets in this exploit do not
  match that boot path. Use the button cold-boot path.
- The matching stock firmware `.bin` for PS75751.7860N (or an already
  extracted stock `product.img`). No firmware is included in this repository.

## Build the payload image

```sh
# 1. Build the two USB helpers
make -C tools

# 2. Extract the stock product image from the OTA .bin (12 MiB ext4)
python3 tools/extract_product.py \
    update-kindle-cypress-PS75751_user_7860_0037146768516.bin product_stock.img
sha256sum product_stock.img
# expect 94a7e94af5693e6e05ad5a951e1e91ecf19fc4f5861ed42fcae9107b8ee5d8fc

# 3. Add the root payload (optionally bake in your adb public key)
python3 tools/make_product_image.py \
    --stock product_stock.img --out product_mod.img \
    --adbkey ~/.android/adbkey.pub
```

`make_product_image.py` works on a copy and never modifies `product_stock.img`.
It creates `/etc` and `/etc/init`, writes `zlock.rc`, `root_service.sh` and
`ghost_grant.ko` with uid/gid 0 and SELinux label `u:object_r:system_file:s0`
(the same label as the stock files), and verifies each file reads back
unchanged. Extra files under `/etc/init/` can be added with
`--add LOCAL:/etc/init/NAME` (for example a generated `hassmic.rc` and
`sepolicy.hassmic` for echo-dot-assist).

## Flash

```sh
# Echo must be in U-Boot fastboot: lsusb shows 18d1:4ee7
python3 tools/cypress_fastboot.py leak       # safety check: layout and pointers
python3 tools/cypress_fastboot.py flash product_mod.img
```

`flash` downloads the image to U-Boot RAM, copies a staged `store write`
command to a second RAM location, calls U-Boot's `run_command` through the
corrupted gadget object, writes `product`, and reads the payload marker back
from eMMC to verify the write. It restores the gadget pointers when done.

After flashing, run `fastboot continue` (tested: boots Android) or power-cycle
the Echo without holding the Volume Down button. The Echo boots Android;
over USB adb it appears as `1949:01d0` and `adb shell` is uid 2000 (`shell`).
Root is available through the `/product/etc/init/root_service.sh` command file:

```sh
adb push my-script.sh /data/local/tmp/ghost/rootcmd.sh
adb shell 'chmod 755 /data/local/tmp/ghost/rootcmd.sh'
# within ~1 s root_service runs it as uid 0 in the shell domain and logs to:
adb shell 'tail -n 80 /data/local/tmp/ghost/root.log'
```

The root service also installs `/product/etc/init/adbkey.pub` into
`/data/misc/adb/adb_keys` when present, closes adb's TCP port 5555 after boot
(USB adb stays), and keeps inbound root listeners on TCP 4444/4445
(blocked from the LAN by the stock iptables policy; reachable locally or via
`adb forward`). Optional `/data/local/tmp/ghost/root.conf` can set
`ROOT_HOST=<ip>` to enable the outbound two-port reverse shell fallback.
Create `/data/local/tmp/ghost/keep-wifi-adb` if you really want adb on TCP
5555 (not recommended; the shell can write the root command file).

## Optional: echo-dot-assist (`hassmic` + Kiosk Satellite)

The `cypress` device port lives in the `echo-dot-assist` repository
(`devices/cypress/`, experimental manual installation; no guided setup yet):
build with the NDK r21e:

```sh
make DEVICE=cypress NDK=/path/to/android-ndk-r21e \
     STOCK=firmware/cypress/rootfs/system/lib
```

`hassmic` runs as user `system` in the shell domain; because SELinux's
userspace state is cached before `ghost_grant.ko` runs, echo-dot-assist also
loads a patched policy early. Generate it with Magisk v30.7's
`magiskpolicy` and `payload/sepolicy.rules`:

```sh
# stock policy: /odm/etc/selinux/precompiled_sepolicy (md5 c7f2f631a7929d9cfb2ca6216def8a27)
tools/make_policy.sh /path/to/magiskpolicy32 stock_precompiled_sepolicy sepolicy.hassmic
# expect 588576 bytes, md5 dfb6cba04319780b039eb143e1af3ac2
```

The stock policy can be extracted from the firmware's `odm.img` (debugfs:
`dump /etc/selinux/precompiled_sepolicy`) or copied from the rooted Echo's
`/odm/etc/selinux/precompiled_sepolicy`. Do not commit the policy; it is
derived from Amazon firmware. The echo-dot-assist port's README has the
manual install steps.

## Notes and limits

- `/system` and `/vendor` are not modified; dm-verity stays enabled there.
- The root hook is only for `/product`; a stock firmware flash of `product`
  removes it. Keep `product_stock.img` and a copy of the device's original
  `product` partition if you plan to experiment.
- Only the boot chain was tested on this build; offsets do not carry over to
  other Fire OS versions. Never let the Echo update (OTA packages are
  disabled by the echo-dot-assist install). Do not write `boot`/`vbmeta`:
  verified boot (AVB) rejects unsigned boot images before the kernel runs.
- Bluetooth and speaker gain are not configured in the echo-dot-assist port
  yet; the voice round-trip (wake word → Assist → TTS) is not verified yet.
- Legal/ToS: root only your own device. This project ships no Amazon
  firmware, APKs, or derived SELinux policy; no vendor contact has been made.
  See [`LICENSE`](LICENSE) (GPL-3.0).

## Credits and thanks

Thank you to everyone whose work this builds on — full details and links are
in [`CREDITS.md`](CREDITS.md):

- **starman2k01** ([echo-show-15-ghostlock](https://github.com/starman2k01/echo-show-15-ghostlock)),
  **BookCatKid** ([hoya-runtime-root](https://github.com/BookCatKid/hoya-runtime-root)),
  and **NebuSec / IonStack** (GhostLock, CVE-2026-43499) for the
  `ghost_grant` / SELinux-relax and `/product` boot-hook lineage.
- **Julian Imhof and contributors** ([Gamer92000/echo-dot-assist](https://github.com/Gamer92000/echo-dot-assist))
  for `hassmic`, the porting framework/scripts, and the `devices/cypress/`
  port that this root hook boots.
- **jxlarrea** ([Kiosk Satellite](https://github.com/jxlarrea/kiosk-satellite))
  for the Home Assistant dashboard app.
- **R0rt1z2**, **k4y0z**, **gamer-firebreak** and the wider Echo modding and
  Home Assistant communities for the public unlock tools, notes and ports.
- **topjohnwu** ([Magisk](https://github.com/topjohnwu/Magisk)) for
  `magiskpolicy`; **xpirt** for `sdat2img`; the **U-Boot**, **Linux kernel**,
  **e2fsprogs**, **pyusb/libusb**, **brotli**, **Python**, **Android
  platform-tools** and **Clang/LLD** maintainers; and **FTVDB** for the
  firmware catalog and metadata.
