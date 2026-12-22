#!/bin/sh
# The stripes of the panel: subpixel.c against tests/stripes.tsv, and havoc in
# the fake compositor (tests/fake-compositor.c --driver) through turns, enter
# and leave (tests/stripes.py).
# Run it in the container, from anywhere:  sh tests/run-stripes.sh
#
# Needs what run-gfx.sh needs, without PIL.
set -eu

top=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

san="-fsanitize=address,undefined -fno-sanitize-recover=undefined -fno-omit-frame-pointer"

gcc -g -O1 -Wall -Wextra -Werror $san -I"$top" -I"$top/tests" \
	-o "$work/test-stripes" "$top/tests/test-stripes.c" "$top/subpixel.c"
"$work/test-stripes" "$top/tests/stripes.tsv"

pd=$(pkg-config --variable=pkgdatadir wayland-protocols)
for p in stable/xdg-shell/xdg-shell unstable/text-input/text-input-unstable-v3 \
	stable/viewporter/viewporter staging/fractional-scale/fractional-scale-v1; do
	b=$(basename "$p")
	wayland-scanner server-header <"$pd/$p.xml" >"$work/$b-server.h"
	wayland-scanner private-code <"$pd/$p.xml" >"$work/$b-protocol.c"
done
gcc -g -O1 -Wall $san -I"$work" -o "$work/fake-compositor" "$top/tests/fake-compositor.c" \
	"$work/xdg-shell-protocol.c" "$work/text-input-unstable-v3-protocol.c" \
	"$work/viewporter-protocol.c" "$work/fractional-scale-v1-protocol.c" \
	$(pkg-config --cflags --libs wayland-server xkbcommon)

mkdir -p "$work/havoc-tree"
(cd "$top" && tar cf - --exclude=.git --exclude='*.o' --exclude=havoc .) | (cd "$work/havoc-tree" && tar xf -)
make -C "$work/havoc-tree" CFLAGS="-g -O1 -Wall $san" LDFLAGS="$san" \
	>"$work/build.log" 2>&1 || { cat "$work/build.log"; exit 1; }
if grep -E 'warning.*(subpixel|stripes|output_|surface_enter|surface_leave|wl_surf_listener|registry_)' "$work/build.log"; then
	echo "FAIL: the stripe code builds with warnings" >&2
	exit 1
fi

export XDG_RUNTIME_DIR=$work
export PYTHONDONTWRITEBYTECODE=1
export ASAN_OPTIONS=detect_leaks=0
python3 "$top/tests/stripes.py" "$work/fake-compositor" "$work/havoc-tree/havoc"
