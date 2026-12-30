#!/usr/bin/env python3
"""Extract the stock product.img from a cypress Fire OS OTA .bin.

Usage: python3 tools/extract_product.py OTA.bin product_stock.img

The OTA is a zip containing product.transfer.list and product.new.dat.br
(block OTA).  Needs the `brotli` command-line tool; the image is 12 MiB
(0xc00000) on cypress.  This is the same layout as Android's sdat2img.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

BLOCK = 4096
PRODUCT_SIZE = 0xC00000


def ranges(s):
    v = [int(x) for x in s.split(",")]
    if v[0] != len(v) - 1 or v[0] % 2:
        raise ValueError(f"bad range set {s!r}")
    return [(v[1 + 2 * i], v[2 + 2 * i]) for i in range(v[0] // 2)]


def read_blocks(tl, dat, out):
    lines = open(tl, "r", encoding="ascii").read().splitlines()
    version = int(lines[0])
    if not 1 <= version <= 4:
        raise ValueError(f"unsupported transfer list version {version}")
    cmds = [l.split(" ", 1) for l in lines[4 if version >= 2 else 2:] if l.strip()]
    end = max(e for c, a in cmds
              if c in ("new", "erase", "zero") for _, e in ranges(a))
    written = 0
    with open(out, "wb") as o, open(dat, "rb") as d:
        o.truncate(end * BLOCK)
        for c, a in cmds:
            if c != "new":
                if c not in ("erase", "zero"):
                    raise ValueError(f"unexpected transfer command {c!r}")
                continue
            for s, e in ranges(a):
                o.seek(s * BLOCK)
                n = (e - s) * BLOCK
                while n:
                    b = d.read(min(n, 1 << 24))
                    if not b:
                        raise ValueError("product.new.dat ends early")
                    o.write(b)
                    n -= len(b)
                    written += len(b)
        if d.read(1):
            raise ValueError("product.new.dat is longer than transfer.list says")
    return end, written // BLOCK


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    ota, out = argv[1], argv[2]
    if not shutil.which("brotli"):
        sys.exit("brotli is required (e.g. apt install brotli)")
    with tempfile.TemporaryDirectory(prefix="cypress-product-") as td:
        with zipfile.ZipFile(ota) as z:
            names = set(z.namelist())
            tl_name = "product.transfer.list"
            if tl_name not in names:
                sys.exit(f"{ota}: no {tl_name}; not a cypress 7860 OTA?")
            z.extract(tl_name, td)
            tl = os.path.join(td, tl_name)
            dat = os.path.join(td, "product.new.dat")
            if "product.new.dat.br" in names:
                br = z.extract("product.new.dat.br", td)
                with open(dat, "wb") as f:
                    subprocess.run(["brotli", "-d", "-c", br], stdout=f, check=True)
            elif "product.new.dat" in names:
                dat = z.extract("product.new.dat", td)
            else:
                sys.exit(f"{ota}: no product.new.dat[.br]")
        blocks, data_blocks = read_blocks(tl, dat, out)
    size = os.path.getsize(out)
    print(f"{out}: {size} bytes ({blocks} blocks, {data_blocks} data), "
          f"expected cypress size {PRODUCT_SIZE:#x}")
    if size != PRODUCT_SIZE:
        print(f"warning: product image is not {PRODUCT_SIZE:#x} bytes", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
