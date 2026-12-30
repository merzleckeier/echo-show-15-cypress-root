# Credits and thanks

This project only exists because of a lot of work by others.  Thank you to
everyone below (and to the wider Echo modding and Home Assistant communities)
for sharing tools, notes, source code and firmware data.

This repository is GPL-3.0 (see `LICENSE`).  It contains only our own code and
documentation; no Amazon firmware, APK, bootloader image, SELinux policy or
other proprietary Amazon file is included.

## U-Boot fastboot vulnerability research (this repository)

- Root cause analysis and exploit code (`tools/cypress_fastboot.py`,
  `tools/uurb.c`, `tools/uctlreq.c`): written for this project against the
  Echo Show 15 (2nd gen, `cypress`) U-Boot fastboot implementation.  The
  source tree used for reading the relevant U-Boot code is Amazon's
  open-source release for the device (`uboot-amlogic`, U-Boot 2019.04,
  GPL-2.0+).  No U-Boot code is copied into this repository, only the
  behaviour is described in `docs/vulnerability.md`.  Thank you to the
  **U-Boot developers** ([u-boot/u-boot](https://github.com/u-boot/u-boot))
  and to Amazon's open-source compliance team for publishing the source.
- Tested on one Echo Show 15 (2nd gen) on Fire OS PS75751.7860N
  (build 0037146768516), kernel 5.4.125-ab15, 2026-12-29/30.

## ghost_grant kernel module / `/product` boot hook

- `module/ghost_grant.c` and the SELinux-offset approach derive from the
  `ghost_grant.ko` module in **starman2k01/echo-show-15-ghostlock**
  ([repository](https://github.com/starman2k01/echo-show-15-ghostlock)),
  which in turn credits **hoya-runtime-root** by **BookCatKid**
  ([BookCatKid/hoya-runtime-root](https://github.com/BookCatKid/hoya-runtime-root),
  GPL-3.0) and the **GhostLock** project by **NebuSec / IonStack**
  (CVE-2026-43499,
  [NebuSec/CyberMeowfia](https://github.com/NebuSec/CyberMeowfia),
  Apache-2.0 / GPL-3.0 combined work; see that repository's `CREDITS.md`).
  Thank you to starman2k01, BookCatKid and NebuSec/IonStack for the module
  lineage, the SELinux-relax notes and the `/product` boot-hook approach.
  Our changes for cypress 7860: the kernel offsets (`sel_netif_sid` anchor,
  `+0x14f4044` to `selinux_state`, clearing `enforcing` at `+1`), the
  `selinux_status_update_setenforce()` status-page update, and the mount
  point (`/product/etc/init/zlock.rc` parsed at boot).  The GhostLock futex
  kernel exploit itself is not used for this 7860 route.  Thank you also to
  **starman2k01** for independently testing this U-Boot fastboot exploit on
  his 7809N unit, confirming the shared U-Boot layout, and sharing the unbrick
  notes (blocked fastboot commands, `store write`, Windows UsbDk, trigger
  `-1`), plus the locked bootloader (`secure: yes`, `unlock_status: 0`) and
  AVB/bootroot findings (a 4-byte `boot.img` change soft-bricked at the Amazon
  logo before the kernel; `boot`/`vbmeta` are in Amazon's signed AVB chain).
- `payload/zlock.rc`, `payload/root_service.sh`: our product-partition
  persistence and root command service for cypress 7860.
- Thank you to the **Linux kernel community** ([kernel.org](https://www.kernel.org/))
  for Linux 5.4.125, whose headers and config were used to build the module.

## Satellite / Home Assistant work we build on

- **echo-dot-assist** by **Julian Imhof** and contributors
  ([Gamer92000/echo-dot-assist](https://github.com/Gamer92000/echo-dot-assist),
  MIT): the Home Assistant satellite software (`hassmic`, `runas`, `boot.sh`,
  `main.sh`, the Android audio/wake/screen backends, `wifictl.dex`,
  `ringbar.dex`, `screen.dex`, `hassmic-home.apk`) and the device-port layout
  and scripts this project's product hook is designed to boot.  Our
  `devices/cypress/` port and the `boot.sh` folder change are built on their
  work.  Thank you to Julian and all echo-dot-assist contributors.
- **Kiosk Satellite** by **jxlarrea**
  ([jxlarrea/kiosk-satellite](https://github.com/jxlarrea/kiosk-satellite)):
  the dashboard app tested on the rooted Echo.
- **Echo modding community**, in particular **R0rt1z2**
  ([R0rt1z2](https://github.com/R0rt1z2): amonet, kamakiri, kaeru) and
  **k4y0z** ([k4y0z](https://github.com/k4y0z): amonet-fastbrick), plus
  **gamer-firebreak** and the other echo-dot-assist port authors, for the
  public unlock tools, documentation and porting work around Amazon's Echo
  devices.  Their routes are not used directly by this cypress U-Boot chain,
  but their work is the foundation of the wider Echo-owner community this
  project is part of.

## Tools and data

- **Magisk v30.7** by **topjohnwu**
  ([topjohnwu/Magisk](https://github.com/topjohnwu/Magisk), GPL-3.0):
  `magiskpolicy` is used at build time to apply `payload/sepolicy.rules` to
  the stock policy.  It is not bundled here.  SHA-256 of the v30.7 32-bit ARM
  `libmagiskpolicy.so`:
  `e5fafc1fa9486950ce9ba476f5723754d260014515ced72b4560238e6c560f3a`.
- **sdat2img** by **xpirt** ([xpirt/sdat2img](https://github.com/xpirt/sdat2img)):
  the product extractor follows Android's standard block-OTA `transfer.list` /
  `new.dat` layout, the same format sdat2img made easy to work with.
- **e2fsprogs / debugfs** (Theodore Ts'o and contributors), **pyusb** and
  **libusb** maintainers, **brotli** maintainers, **Python**, **Android
  platform-tools (`adb` / `fastboot`)** and **Clang/LLD**: the tools this
  repository's build and flashing scripts rely on.
- **FTVDB** ([ftvdb.com/echo/firmware/com.amazon.cypress.os/](https://ftvdb.com/echo/firmware/com.amazon.cypress.os/))
  and its maintainers/contributors: public Fire OS firmware packages and
  partition/build metadata used to identify and verify PS75751.7860N.
- **Echo Show 15 (2nd gen) partition information and firmware catalog**
  from the public Echo modding community.

## Tested device

- Echo Show 15 (2nd gen, 2024), model label **CP38RE**
  (`ro.product.model=AEOCY`, `ro.product.device=cypress`), Fire OS 7.0 /
  Android 9 SDK 28, build **PS75751.7860N** / **0037146768516**, kernel
  **5.4.125-ab15**, U-Boot `01.01.250805.194532`.  Fastboot reported
  `secure: yes`, `unlocked: yes` and `unlock_status: 0`; normal
  `flash`/`erase`/`oem` commands were blocked while `store write` through the
  U-Boot bug worked.  Other builds were not tested.
