# Flashing, recovery, and brick avoidance

## What gets written

Only the raw `/product` partition (12 MiB, `0xc00000`, ext4) is written.
`/system`, `/vendor`, `/odm`, `boot` and the bootloader are not touched by the
exploit.  The stock `product` image inside the official OTA is:

```
partition: product
size:      12582912 bytes (0xc00000)
sha256:    94a7e94af5693e6e05ad5a951e1e91ecf19fc4f5861ed42fcae9107b8ee5d8fc  (PS75751.7860N)
```

The OTA `.bin` itself is
`update-kindle-cypress-PS75751_user_7860_0037146768516.bin`,
sha256 `ba8e34e54ec3d58cbb0fb162057982a94d6ed8b4fba591e80583ebde6c52aced`.
Keep both the OTA and your built `product_stock.img` somewhere safe.

## Entering / leaving U-Boot fastboot

On the tested Echo Show 15 2nd gen, U-Boot fastboot shows up on USB as
`18d1:4ee7` (Google fastboot gadget; U-Boot's `do_fastboot`).  The tested way
in is a **cold boot with the Volume Down (minus) button held**: power off,
hold minus, power on, wait for `18d1:4ee7`, release the button.  (During
development a rubber band held the minus button.)

`adb reboot bootloader` also reaches `18d1:4ee7`, but that boot path produces a
**different U-Boot heap layout**; the exploit's offsets and the safety check
(`leak[0x1040] == 0xdff32a59`) are for the cold-boot-with-minus path and refuse
the `adb reboot bootloader` layout.  Use the button path to flash/exploit.

After a successful flash, `fastboot continue` boots Android (verified), or
power-cycle without holding minus.  Fire OS appears as `1949:01d0` and adb
works.

## Independent unbrick report (7809N)

starman2k01 (author of the GhostLock root for this Echo) tested this exploit on
a PS75751.7809N unit (kernel `5.4.125-ab7`) whose U-Boot fastboot refused all
normal `flash`/`erase`/`oem` commands with `FAIL blocked command`:

- Fastboot reported `secure: yes`, `unlocked: yes` and `unlock_status: 0`.
  The bootloader is locked despite `unlocked: yes`; normal `flash`, `erase`,
  `oem`, `fastboot boot` and `flashing unlock` all return `FAIL blocked
  command`.
- The signed U-Boot image was byte-identical to 7860N's; the leak layout check
  (`0xdff32a59`, `descriptors == 0`, cold boot with Volume Down held) passed.
- `store write` through `run_command` still worked despite the blocked normal
  commands. It restored the stock 32 MiB `boot` partition (hash verified, read
  back) and the Echo booted again without disassembly.
- On Windows the libusb port needed the UsbDk backend; the trigger helper
  sometimes returned `-1` while the command still executed (verify with a
  read-only `store read` first).
- This trick bypasses the normal fastboot command gate on that unit; it is
  still only a bootloader/`store` write and does not change the kernel-side
  requirement: `ghost_grant.ko` must match the kernel build (7860N,
  `5.4.125-ab15`).

## Why not bootroot (custom boot image)

Bootroot / a custom kernel or LineageOS does not work on this device:

- `boot` and `vbmeta` are covered by Amazon's signed AVB chain. Editing
  `boot.img` changes the `vbmeta` digest; without Amazon's key `vbmeta` cannot
  be re-signed. starman2k01's soft-brick was exactly this: a 4-byte kernel
  change in `boot.img` (`/init` → `/sh`) made the unit hang at the Amazon logo
  **before the kernel started**.
- `store write` can write raw `boot`/`vbmeta` partitions, but cannot make the
  locked bootloader trust an unsigned image. Do not try to boot a modified
  `boot`/`vbmeta`.
- The working persistence is the `/product` hook plus a kernel-matching
  `ghost_grant.ko` (no modification of `boot`, `vbmeta`, `/system` or
  `/vendor`).

## Safety checks in the tool

`tools/cypress_fastboot.py` refuses to touch the gadget if the leak does not
look like PS75751.7860N:

- `leak[0x1040] == 0xdff32a59` (the `usb_configuration.label` pointer of this
  U-Boot build);
- `interface[0]` (leak offset `0x10a8`) is non-zero and not already the
  scratch address;
- `descriptors` (leak offset `0x1050`) is still `NULL`.

If these checks fail, power off and cold-boot with Volume Down held (or, if
you came from another build/boot path, do not flash without re-deriving the
offsets; see `docs/vulnerability.md`).  `flash` also checks that the image is
exactly 12 MiB and contains the root payload marker before it downloads or
writes anything.

## If something goes wrong

1. **Echo does not boot Fire OS / loops.** Power off and cold-boot with
   Volume Down held until `18d1:4ee7` appears.  Check the layout, then restore
   the stock product image:
   ```sh
   python3 tools/cypress_fastboot.py leak
   python3 tools/cypress_fastboot.py flash product_stock.img --allow-unmarked
   ```
   The stock image has no payload marker, so `--allow-unmarked` is needed.
   `flash` only skips the marker check; it still enforces the 12 MiB cypress
   product size and never touches other partitions.
2. **USB adb works but the root hook is broken.** You can still boot Fire OS
   and use `adb` as uid 2000; to fix `/product` you need U-Boot fastboot again
   (cold boot with Volume Down held).
3. **Never flash other partitions** (`uboot`, `boot`, `system`, `vendor`,
   `odm`, `vbmeta`) with random images; the exploit only needs `product`.
   Keep OTA updates disabled so the build doesn't move out from under the
   offsets.

## If the fastboot gadget is left half-modified

The heap pointers overwritten by the exploit last until the next boot.  If a
script is interrupted (Ctrl-C, killed USB), power-cycle the Echo before
running it again; a fresh boot has a clean gadget.  Leaving the interface
pointer at a scratch address can make the USB gadget misbehave until reset.
