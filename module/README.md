# ghost_grant module source

`ghost_grant.c` is the source for `payload/ghost_grant.ko` (sha256
`35204a520b6c1d13a699ef5b349f1706e294350f31ced7cf3b9155191ef52fba`).
It is a GPL kernel module for the Echo Show 15 2nd gen (`cypress`) on
Fire OS PS75751.7860N, kernel `5.4.125-ab15`.

See `../docs/selinux.md` for the offsets and why the module does what it
does.  The prebuilt `.ko` was built against vanilla Linux 5.4.125 headers
with this device's kernel config, clang + ld.lld, with
`-fno-stack-protector -fno-sanitize=all -fno-asynchronous-unwind-tables`.
The `Makefile` only tells kbuild the object name and flags; build from a
prepared 5.4.125 tree whose `UTS_RELEASE` is `5.4.125-ab15`:

```sh
make -C /path/to/linux-5.4.125 M=$PWD \
     CC=clang LD=ld.lld modules
modinfo ghost_grant.ko   # must say vermagic: 5.4.125-ab15 SMP preempt mod_unload modversions aarch64
```

The prebuilt copy is provided so users do not need a kernel tree just to
build the product image.  Rebuilding the module requires matching the
device's exact vermagic; otherwise `insmod` fails.
