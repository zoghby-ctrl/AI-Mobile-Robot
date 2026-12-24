"""Animate the existing Uno frames in a laptop window when the shield is offline."""
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Thread
from contextlib import contextmanager
import re
import os
import subprocess
import sys

HEADER = Path(__file__).resolve().parents[2] / "firmware/Board-sketches/RobotFaceUno/eyes.h"
MODES = b"ILTS"
COLORS = ("#28daff", "#30f5a0", "#ffb742", "#bca2ff")


def frames():
    source = HEADER.read_text(encoding="ascii")
    def parse(name):
        values = re.search(name + r"\[\] PROGMEM = \{(.*?)\};", source, re.S)[1]
        return [int(v) for v in re.findall(r"\d+", values)]
    runs, rows, spans = map(parse, ("faceRuns", "rowOffsets", "rowSpans"))
    for offset in parse("faceStartOffsets"):
        rectangles = []
        y = 0
        while y < 64:
            height, row = runs[offset:offset+2]
            offset += 2
            if height < 1 or y + height > 64:
                raise ValueError("Invalid face frame")
            j = rows[row]
            for k in range(j+1, j+1+2*spans[j], 2):
                rectangles.append((spans[k], y, spans[k+1], y+height))
            y += height
        yield rectangles


@contextmanager
def window():
    proc = subprocess.Popen([sys.executable, "-B", "-m", "pc.robot_voice.local_face"],
                            stdin=subprocess.PIPE, bufsize=0,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        yield proc
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait()


def main():
    import tkinter as tk
    packed = list(frames())
    queue = SimpleQueue()
    def read_input():
        while True:
            code = os.read(sys.stdin.fileno(), 1)
            queue.put(code)
            if not code:
                return
    Thread(target=read_input, daemon=True).start()
    root = tk.Tk()
    root.title("ECU Robot   •   F for full screen   •   Esc to end")
    root.geometry("800x400")
    canvas = tk.Canvas(root, bg="black", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    root.bind("<Escape>", lambda event: root.destroy())
    root.bind("<Return>", lambda event: root.destroy())
    root.bind("<f>", lambda event: root.attributes("-fullscreen", not root.attributes("-fullscreen")))
    state, index = 0, 0
    def draw():
        nonlocal state, index
        while True:
            try:
                code = queue.get_nowait()
            except Empty:
                break
            if not code:
                root.destroy()
                return
            if code in MODES and state != MODES.index(code):
                state, index = MODES.index(code), 0
        w, h = canvas.winfo_width(), canvas.winfo_height()
        scale = min(w/128, h/64)
        x0, y0 = (w-128*scale)/2, (h-64*scale)/2
        canvas.delete("all")
        for x,y,a,b in packed[24*state+index]:
            canvas.create_rectangle(round(x0+scale*x), round(y0+scale*y),
                                    round(x0+scale*a), round(y0+scale*b),
                                    fill=COLORS[state], outline="")
        index = (index+1)%24
        root.after(95, draw)
    root.after(60, draw)
    root.mainloop()


if __name__ == "__main__":
    main()
