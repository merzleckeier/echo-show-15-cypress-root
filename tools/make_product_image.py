#!/usr/bin/env python3
"""Build a modified cypress /product ext4 image from the stock product image.

Usage:
  python3 tools/make_product_image.py --stock product_stock.img --out product_mod.img \
      [--module payload/ghost_grant.ko] [--adbkey ~/.android/adbkey.pub] \
      [--add localfile:/etc/init/name ...]

By default writes the root payload payload/zlock.rc, payload/root_service.sh
and payload/ghost_grant.ko to /etc/init/ in the image, with mode/owner and
SELinux xattr u:object_r:system_file:s0 like the stock files.  The stock image
is never overwritten.  Needs e2fsprogs (debugfs).
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PRODUCT_SIZE = 0xC00000
TARGET_RE = re.compile(r"^/etc/init/[A-Za-z0-9._+-]+$")


def debugfs(image, request, extra=None):
    cmd = ["debugfs", "-R", request, image]
    if extra:
        cmd = ["debugfs", *extra, image]
    return subprocess.run(cmd, capture_output=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stock", required=True, help="stock product.img (12 MiB)")
    ap.add_argument("--out", required=True, help="output image (must differ)")
    ap.add_argument("--module", default=os.path.join(ROOT, "payload", "ghost_grant.ko"))
    ap.add_argument("--zlock", default=os.path.join(ROOT, "payload", "zlock.rc"))
    ap.add_argument("--root-service", default=os.path.join(ROOT, "payload", "root_service.sh"))
    ap.add_argument("--adbkey", help="optional adb public key for /etc/init/adbkey.pub")
    ap.add_argument("--add", action="append", default=[], metavar="LOCAL:/etc/init/NAME",
                    help="extra file to add under /etc/init/ (repeatable)")
    args = ap.parse_args(argv)

    if os.path.abspath(args.stock) == os.path.abspath(args.out):
        sys.exit("--out must differ from --stock")
    if shutil.which("debugfs") is None:
        sys.exit("debugfs not found (install e2fsprogs)")
    if not os.path.isfile(args.stock):
        sys.exit(f"no stock image {args.stock}")
    if os.path.getsize(args.stock) != PRODUCT_SIZE:
        sys.exit(f"{args.stock}: size {os.path.getsize(args.stock)} is not cypress product size {PRODUCT_SIZE:#x}")

    files = []
    def add(local, target, mode):
        if not TARGET_RE.match(target):
            sys.exit(f"unsupported target {target!r} (must be /etc/init/NAME)")
        if not os.path.isfile(local):
            sys.exit(f"missing payload file {local}")
        files.append((local, target, mode))

    add(args.zlock, "/etc/init/zlock.rc", 0o100644)
    add(args.root_service, "/etc/init/root_service.sh", 0o100755)
    add(args.module, "/etc/init/ghost_grant.ko", 0o100644)
    if args.adbkey:
        add(args.adbkey, "/etc/init/adbkey.pub", 0o100644)
    for spec in args.add:
        if ":" not in spec:
            sys.exit(f"--add wants LOCAL:/etc/init/NAME, got {spec!r}")
        local, target = spec.rsplit(":", 1)
        if not target.startswith("/"):
            target = "/" + target
        add(local, target, 0o100644)

    seen = set()
    for _, target, _ in files:
        if target in seen:
            sys.exit(f"duplicate target {target}")
        seen.add(target)

    shutil.copyfile(args.stock, args.out)
    with tempfile.TemporaryDirectory(prefix="cypress-product-build-") as td:
        ctx = os.path.join(td, "selinux_ctx.bin")
        with open(ctx, "wb") as f:
            f.write(b"u:object_r:system_file:s0\0")
        cmds = ["mkdir etc", "mkdir etc/init"]
        staged = []
        for i, (local, target, mode) in enumerate(files):
            staged_path = os.path.join(td, f"f{i}")
            shutil.copyfile(local, staged_path)
            staged.append((staged_path, target, mode))
            cmds.append(f"write {staged_path} {target.lstrip('/')}")
        for path, mode in [("/etc", 0o40755), ("/etc/init", 0o40755)]:
            cmds += [f"set_inode_field {path} mode 0{mode:o}",
                     f"set_inode_field {path} uid 0",
                     f"set_inode_field {path} gid 0",
                     f"ea_set -f {ctx} {path} security.selinux"]
        for _, target, mode in staged:
            cmds += [f"set_inode_field {target} mode 0{mode:o}",
                     f"set_inode_field {target} uid 0",
                     f"set_inode_field {target} gid 0",
                     f"ea_set -f {ctx} {target} security.selinux"]
        cmdfile = os.path.join(td, "commands")
        with open(cmdfile, "w") as f:
            f.write("\n".join(cmds) + "\n")
        r = debugfs(args.out, None, ["-w", "-f", cmdfile])
        if r.returncode != 0:
            sys.exit(f"debugfs failed:\n{r.stderr.decode(errors='replace')}")
        # Verify each payload file reads back unchanged.
        for local, target, _ in files:
            r = debugfs(args.out, f"cat {target}")
            if r.returncode != 0 or r.stdout != open(local, "rb").read():
                sys.exit(f"readback mismatch for {target}")

    data = open(args.out, "rb").read()
    if len(data) != PRODUCT_SIZE:
        sys.exit(f"built image has unexpected size {len(data)}")
    marker = b"# Echo Show 15 (2nd gen, cypress) root payload"
    off = data.find(marker)
    print(f"wrote {args.out} ({len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()})")
    print(f"payload marker at image offset {off:#x}")
    if off < 0:
        sys.exit("warning: zlock marker not found in image")
    return 0


if __name__ == "__main__":
    sys.exit(main())
