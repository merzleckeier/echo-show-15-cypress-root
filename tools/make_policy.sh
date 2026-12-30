#!/bin/sh
# Generate the patched SELinux monolith policy for cypress (optional; needed
# for echo-dot-assist's shell-domain services whose userspace checks run
# before the permissive status page update is seen).
#
#   tools/make_policy.sh MAGISKPOLICY STOCK_PRECOMPILED_SEPOLICY OUT
#
# MAGISKPOLICY is Magisk v30.7's 32-bit ARM libmagiskpolicy.so
# (sha256 e5fafc1fa9486950ce9ba476f5723754d260014515ced72b4560238e6c560f3a),
# run on the Echo as a 32-bit Android executable or under qemu-arm on the PC.
# STOCK_PRECOMPILED_SEPOLICY is /odm/etc/selinux/precompiled_sepolicy of the
# matching firmware (PS75751.7860N: md5 c7f2f631a7929d9cfb2ca6216def8a27).
set -e
if [ $# -ne 3 ]; then
    echo "usage: $0 MAGISKPOLICY STOCK_PRECOMPILED_SEPOLICY OUT" >&2
    exit 2
fi
MP=$1 STOCK=$2 OUT=$3
RULES=$(cd "$(dirname "$0")/.." && pwd)/payload/sepolicy.rules
[ -x "$MP" ] || { echo "not executable: $MP" >&2; exit 1; }
[ -s "$STOCK" ] || { echo "no stock policy: $STOCK" >&2; exit 1; }
"$MP" --load "$STOCK" --apply "$RULES" --save "$OUT"
[ -s "$OUT" ] || { echo "no output produced" >&2; exit 1; }
echo "$OUT: $(wc -c < "$OUT") bytes, md5 $(md5sum "$OUT" | cut -d' ' -f1)"
