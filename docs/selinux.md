# SELinux permissive and the product hook

## Why `/product`

The Echo Show 15 2nd gen has dm-verity on `/system` and `/vendor`, but
`/product` is a 12 MiB ext4 partition (`0xc00000`) that is not covered by it.
Android init parses `/product/etc/init/*.rc` at boot.  The root payload
therefore lives in `/product/etc/init/`; `/system` and `/vendor` stay
untouched.

## `ghost_grant.ko`

`payload/ghost_grant.ko` is loaded by `zlock.rc` at `on fs`:

```
on fs
    insmod /product/etc/init/ghost_grant.ko
```

It is a tiny GPL module (source in `module/ghost_grant.c`) built against
vanilla Linux 5.4.125 headers with the Echo's kernel config
(`vermagic=5.4.125-ab15 SMP preempt mod_unload modversions aarch64`).  The
kernel has `CONFIG_MODULES=y`, `CONFIG_MODVERSIONS=y` but no module signature
enforcement, and 5.4's `check_version()` accepts an empty `__versions`
section for this module (the only imported symbol is
`kallsyms_lookup_name`).  The module exports nothing else.

`struct selinux_state` is a BSS symbol and is not in kallsyms (KALLSYMS_ALL
is off), so the module finds it from the exported-in-kallsyms symbol
`sel_netif_sid`:

```
selinux_state = sel_netif_sid + 0x14f4044   (this Image, PS75751.7860N)
```

(The 7809N kernel in the GhostLock repository used `+0x14f4050`; the
difference is exactly this image's layout.)  `struct selinux_state.enforcing`
is the byte at `selinux_state + 1`; the module clears it to 0.

The kernel being permissive is not enough for userspace: libselinux and
several Android services cache/read the SELinux status page.  The module also
calls `selinux_status_update_setenforce(&selinux_state, 0)` so the status page
reports permissive (`/sys/fs/selinux/enforce` reads 0, `getenforce` says
`Permissive`, and the settings page reports enforcing=0).

### Building the module

Verified module hash: `35204a520b6c1d13a699ef5b349f1706e294350f31ced7cf3b9155191ef52fba`
(`payload/ghost_grant.ko`).  The required build environment:
- vanilla `linux-5.4.125` source;
- the device's `kernel_config.txt` (`/proc/config.gz`) used with a matching
  build tree so `includes/generated/utsrelease.h` is `5.4.125-ab15` and the
  module vermagic matches;
- clang + ld.lld (the tested build used clang 23.1.7 / ld.lld; `module/Makefile`
  adds `-fno-stack-protector -fno-sanitize=all -fno-asynchronous-unwind-tables`);
- the placeholder `.plt`, `.init.plt` and `.text.ftrace_trampoline` sections
  in `ghost_grant.c` are required by arm64's module loader on 5.4;
- `modinfo payload/ghost_grant.ko` must show
  `vermagic: 5.4.125-ab15 SMP preempt mod_unload modversions aarch64`.

The prebuilt module is included so the image can be built without a kernel
tree; rebuild only if you change the source or verify offsets on another
build.

## Patched policy for echo-dot-assist

`ghost_grant.ko` makes the kernel permissive, but init, servicemanager and
property_service start before the module loads in second-stage boot and cache
their libselinux enforcing state.  For the `hassmic` install (echo-dot-assist),
a patched monolith policy is loaded very early as well.

`payload/sepolicy.rules` (Magisk policy syntax) grants the `shell` domain
(the domain of the product-hook root services, `main.sh` and `runas`) every
property and service lookup:

```
allow shell property_type property_service set
allow shell service_manager_type service_manager find
allow shell hwservice_manager_type hwservice_manager find
allow shell vndservice_manager_type service_manager find
allow shell fireos_service_type service_manager find
```

Generate the policy from the stock firmware file with Magisk v30.7's
`libmagiskpolicy.so` (32-bit ARM; run on the Echo or under `qemu-arm`):

```sh
tools/make_policy.sh /path/to/magiskpolicy32 stock_precompiled_sepolicy sepolicy.hassmic
```

Inputs and expected results for PS75751.7860N:

| Item | Value |
|---|---|
| stock policy | `/odm/etc/selinux/precompiled_sepolicy` (in `odm.img`; also on the Echo) |
| stock md5 | `c7f2f631a7929d9cfb2ca6216def8a27` (588516 bytes) |
| generated policy | `sepolicy.hassmic` |
| generated size / md5 | `588576` bytes / `dfb6cba04319780b039eb143e1af3ac2` |

Do not commit the generated `sepolicy.hassmic`; it is derived from Amazon
firmware.  The echo-dot-assist port loads it at `early-boot` with a single
`dd bs=588576 count=1` write to `/sys/fs/selinux/load` (a single full-policy
write), from `/product/etc/init/sepolicy.hassmic`.

## Root service

`payload/root_service.sh` is started by `zlock.rc` as uid 0 in
`u:r:shell:s0`.  On boot it waits for `sys.boot_completed`, installs
`/product/etc/init/adbkey.pub` if present, closes the Wi-Fi adb port opened
during bring-up, and then polls `/data/local/tmp/ghost/rootcmd.sh` every
second, moving it to `rootcmd.run` and executing it with `/system/bin/sh`
(output in `/data/local/tmp/ghost/root.log`).  The directory is mode 0777 so
the ordinary adb shell (uid 2000) can drop the script.  Anyone with adb shell
access therefore has root through this channel; keep adb authorized with your
own key and do not expose adb on the network.
