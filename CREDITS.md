# Credits and provenance

This repository is GPL-3.0 (see `LICENSE`). It contains only our own code and
documentation; no Amazon firmware, APK, bootloader image, SELinux policy or
other proprietary Amazon file is included.

## U-Boot fastboot vulnerability research (this repository)

- Root cause analysis and exploit code (`tools/cypress_fastboot.py`,
  `tools/uurb.c`, `tools/uctlreq.c`): written for this project against the
  Echo Show 15 (2nd gen, `cypress`) U-Boot fastboot implementation.  The
  source tree used for reading the relevant U-Boot code is Amazon's
  open-source release for the device (`uboot-amlogic`, U-Boot 2019.04,
  GPL-2.0+); no U-Boot code is copied into this repository, only the
  behaviour is described in `docs/vulnerability.md`.
- Tested on one Echo Show 15 (2nd gen) on Fire OS PS75751.7860N
  (build 0037146768516), kernel 5.4.125-ab15, 2026-12-29/30.

## ghost_grant kernel module / `/product` boot hook

- `module/ghost_grant.c` and the SELinux-offset approach derive from the
  `ghost_grant.ko` module in **starman2k01/echo-show-15-ghostlock**, which in
  turn credits **hoya-runtime-root** (BookCatKid, GPL-3.0) and the
  **GhostLock** project by **NebuSec / IonStack** (CVE-2026-43499,
  Apache-2.0 / GPL-3.0 combined work; see that repository's `CREDITS.md`).
  Our changes for cypress 7860: the kernel offsets (`sel_netif_sid` anchor,
  `+0x14f4044` to `selinux_state`, clearing `enforcing` at `+1`), the
  `selinux_status_update_setenforce()` status-page update, and the mount
  point (`/product/etc/init/zlock.rc` parsed at boot). The GhostLock futex
  kernel exploit itself is not used for this 7860 route.
- `payload/zlock.rc`, `payload/root_service.sh`: our product-partition
  persistence and root command service for cypress 7860.

## Tools and credits

- **Magisk v30.7** by topjohnwu (GPL-3.0): `magiskpolicy` is used at build
  time to apply `payload/sepolicy.rules` to the stock policy. It is not
  bundled here. SHA-256 of the v30.7 32-bit ARM `libmagiskpolicy.so`:
  `e5fafc1fa9486950ce9ba476f5723754d260014515ced72b4560238e6c560f3a`.
- **echo-dot-assist** by Julian Imhof and contributors (MIT): the Home
  Assistant satellite port for cypress lives there
  (`devices/cypress/`, experimental manual install); this repository only
  provides the root hook and optionally the policy rules for it.
- **sdat2img** algorithm: the product extractor follows Android's standard
  `transfer.list` / `new.dat` block map layout (the same as `sdat2img`).
- **Echo Show 15 (2nd gen) partition information / firmware catalog**:
  public firmware packages from FTVDB (`ftvdb.com/echo/firmware/com.amazon.cypress.os/`).

## Tested device

- Echo Show 15 (2nd gen, 2024), model label **CP38RE**
  (`ro.product.model=AEOCY`, `ro.product.device=cypress`), Fire OS 7.0 /
  Android 9 SDK 28, build **PS75751.7860N** / **0037146768516**, kernel
  **5.4.125-ab15**, U-Boot `01.01.250805.194532`, serial reported
  `unlocked: yes` (locked bootloaders and other builds were not tested).
