"""The stripes of the panel as havoc works them out, in the fake compositor.

usage: stripes.py FAKE_COMPOSITOR HAVOC

havoc prints "havoc: stripes NAME" with HAVOC_STRIPES_DEBUG set whenever the
value changes; the compositor sends wl_output.geometry and done, and
wl_surface.enter and leave. Nothing may be committed for any of it.
"""
import sys
import tempfile
import time

from harness import Comp

comp, havoc = sys.argv[1:3]
# wl_output.subpixel
UNKNOWN, HRGB, HBGR = 0, 2, 3
failed = 0


class Run:
    def __init__(self, outputs):
        # havoc appends; said() reads through a file offset of its own
        self.log = tempfile.NamedTemporaryFile("a")
        self.c = Comp(comp, havoc, stderr=self.log,
                      env={"HAVOC_STRIPES_DEBUG": "1"},
                      args=("--output", "240x320", "--outputs", str(outputs)))
        self.commits = 0

    def said(self):
        with open(self.log.name) as log:
            return [line.split()[2] for line in log
                    if line.startswith("havoc: stripes ") and
                    line.endswith("\n")]

    def expect(self, what, want):
        global failed
        end = time.time() + 3
        while self.said() != want and time.time() < end:
            time.sleep(0.02)
        # quiet: nothing more is said and nothing is drawn
        commits = self.c.wait()
        ok = self.said() == want and not commits
        print("%s: %s: %s, %d commits" % (
            "PASS" if ok else "FAIL", what, " ".join(self.said()),
            len(commits)))
        failed += not ok

    def turn(self, output, subpixel, transform):
        self.c.cmd("geometry %d %d %d" % (output, subpixel, transform))
        self.c.cmd("done %d" % output)


r = Run(1)
with r.c:
    want = ["none"]
    r.expect("unknown layout", want)
    r.c.cmd("geometry 0 %d 0" % HRGB)
    r.expect("geometry without done", want)
    r.c.cmd("done 0")
    want.append("horizontal_rgb")
    r.expect("one output, no enter", want)
    r.c.cmd("enter 0")
    r.expect("enter", want)
    for transform, name in ((1, "vertical_rgb"), (2, "horizontal_bgr"),
                            (3, "vertical_bgr"), (0, "horizontal_rgb")):
        r.turn(0, HRGB, transform)
        want.append(name)
        r.expect("transform %d" % transform, want)
    r.turn(0, UNKNOWN, 0)
    want.append("none")
    r.expect("unknown again", want)

r = Run(2)
with r.c:
    want = ["none"]
    r.turn(0, HRGB, 0)
    r.turn(1, HBGR, 0)
    r.expect("two outputs, no enter", want)
    r.c.cmd("enter 0")
    want.append("horizontal_rgb")
    r.expect("enter the first", want)
    r.c.cmd("enter 1")
    want.append("none")
    r.expect("on two that differ", want)
    r.c.cmd("leave 0")
    want.append("horizontal_bgr")
    r.expect("leave the first", want)
    r.c.cmd("leave 1")
    r.expect("on no output, covered", want)
    r.turn(1, HBGR, 1)
    want.append("vertical_bgr")
    r.expect("the last output turns", want)
    r.c.cmd("enter 1")
    r.expect("on the second again", want)
    r.c.cmd("unplug 1")
    want.append("horizontal_rgb")
    r.expect("the second is unplugged, no leave", want)

sys.exit(1 if failed else 0)
