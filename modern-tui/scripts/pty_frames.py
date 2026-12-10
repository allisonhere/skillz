#!/usr/bin/env python3
"""Drive a TUI in a real pty and read its screen with a terminal emulator (pyte).

Use it when a unit test cannot answer the question: does an animation actually
advance, does a mouse click do what a key does, does the page fit at 24 rows.
tmux capture-pane shows one frame; this shows how frames change over time.

    pip install pyte      # once

    pty_frames.py --rows 36 --cols 110 --env XDG_CONFIG_HOME=/tmp/sb/config \
        --env XDG_DATA_HOME=/tmp/sb/data -- ./app \
        wait:2 key:S wait:1 find:About click:About frames:8,0.3 dump

Steps (run in order):
  wait:SECS           let the app run and draw
  key:TEXT            send TEXT; \\r \\n \\t \\x1b escapes are decoded
  find:TEXT           remember the first screen cell where TEXT appears
  click:TEXT|COL,ROW  left-click (SGR mouse) at the cell find: found for TEXT,
                      or at 1-based COL,ROW
  frames:N,INTERVAL   sample N frames INTERVAL seconds apart and print how many
                      lines changed between neighbours (0 = frozen)
  dump                print the current screen
  bytes:SECS          print how many bytes the app wrote in SECS seconds
"""
import argparse
import fcntl
import os
import pty
import select
import struct
import sys
import termios
import time

import pyte


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", type=int, default=36)
    ap.add_argument("--cols", type=int, default=110)
    ap.add_argument("--env", action="append", default=[], metavar="K=V")
    ap.add_argument("cmd", nargs=argparse.REMAINDER, help="-- program [args] step...")
    args = ap.parse_args()
    cmd = args.cmd[1:] if args.cmd and args.cmd[0] == "--" else args.cmd
    split = next((i for i, a in enumerate(cmd) if ":" in a or a == "dump"), len(cmd))
    prog, steps = cmd[:split], cmd[split:]
    if not prog:
        ap.error("give the program after --")

    env = dict(os.environ, TERM="xterm-256color", COLORTERM="truecolor")
    env.update(e.split("=", 1) for e in args.env)
    pid, fd = pty.fork()
    if pid == 0:
        os.execvpe(prog[0], prog, env)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", args.rows, args.cols, 0, 0))
    screen = pyte.Screen(args.cols, args.rows)
    stream = pyte.ByteStream(screen)
    written = [0]

    def pump(secs):
        end = time.time() + secs
        while time.time() < end:
            ready, _, _ = select.select([fd], [], [], 0.05)
            if ready:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    return
                written[0] += len(data)
                stream.feed(data)

    def send(text):
        os.write(fd, text.encode().decode("unicode_escape").encode("latin-1", "ignore") if "\\" in text else text.encode())

    found = {}
    for step in steps:
        name, _, arg = step.partition(":")
        if name == "wait":
            pump(float(arg))
        elif name == "key":
            send(arg)
            pump(0.4)
        elif name == "find":
            for row, line in enumerate(screen.display):
                if arg in line:
                    found[arg] = (line.index(arg) + 1, row + 1)
                    break
            else:
                print(f"find:{arg}: not on screen", file=sys.stderr)
        elif name == "click":
            col, row = found[arg] if arg in found else map(int, arg.split(","))
            os.write(fd, f"\x1b[<0;{col};{row}M\x1b[<0;{col};{row}m".encode())
            pump(0.5)
        elif name == "frames":
            n, interval = arg.split(",")
            frames = []
            for _ in range(int(n)):
                pump(float(interval))
                frames.append(list(screen.display))
            changed = sum(1 for a, b in zip(frames, frames[1:]) for x, y in zip(a, b) if x != y)
            print(f"frames:{arg} lines changed between neighbours: {changed}")
        elif name == "bytes":
            written[0] = 0
            pump(float(arg))
            print(f"bytes:{arg} written: {written[0]}")
        elif name == "dump":
            print("\n".join(line.rstrip() for line in screen.display))
        else:
            ap.error(f"unknown step {step!r}")
    try:
        os.kill(pid, 9)
    except ProcessLookupError:
        pass


if __name__ == "__main__":
    main()
