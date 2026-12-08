"""THERMOCOOL - real-time dashboard for the Thermistor Sensor Based Automatic Air Cooling System.

Reads ``<temperature>,<fanState>`` lines sent by the Arduino over USB serial and shows
live temperature, fan status, control mode, a temperature-history graph and the
cooling logic. The dashboard only displays data; the Arduino controls the fan.

Usage
    python thermocool.py --port COM7            # Windows
    python thermocool.py --port /dev/ttyACM0    # Linux / macOS
    python thermocool.py --demo                 # simulated data, no hardware needed
    python thermocool.py --list-ports
    python thermocool.py --port COM7 --log readings.csv
"""

from __future__ import annotations

import argparse
import csv
import math
import queue
import random
import sys
import threading
import time
import tkinter as tk
from collections import deque
from datetime import datetime
from pathlib import Path
from tkinter import font as tkfont

import thermistor_math as tm

# ---- Theme -------------------------------------------------------------------
BG = "#0a1322"
CARD = "#12233a"
GRID = "#22344d"
TEXT = "#f1f5f9"
MUTED = "#94a3b8"
CYAN = "#4cc9f0"
GREEN = "#34d399"
PINK = "#f9a8b8"
PURPLE = "#a78bfa"
ORANGE = "#fbbf77"
BLUE = "#60a5fa"

REFRESH_MS = 100


# ---- Data sources --------------------------------------------------------------
class SerialSource(threading.Thread):
    """Reads lines from the Arduino in a background thread and queues parsed readings."""

    def __init__(self, port: str, baud: int, out: queue.Queue):
        super().__init__(daemon=True)
        self.port, self.baud, self.out = port, baud, out
        self._stop = threading.Event()

    def run(self) -> None:
        try:
            import serial  # pyserial
        except ImportError:
            self.out.put(("error", "pyserial is not installed: pip install -r requirements.txt"))
            return
        while not self._stop.is_set():
            try:
                with serial.Serial(self.port, self.baud, timeout=2) as ser:
                    self.out.put(("status", f"Connected to {self.port}"))
                    while not self._stop.is_set():
                        raw = ser.readline().decode("ascii", errors="ignore")
                        reading = tm.parse_line(raw)
                        if reading:
                            self.out.put(("data", reading, raw.strip()))
            except Exception as exc:  # port busy, unplugged, wrong name...
                self.out.put(("error", f"{self.port}: {exc}"))
                self._stop.wait(2.0)  # retry, so re-plugging the board just works

    def stop(self) -> None:
        self._stop.set()


class DemoSource(threading.Thread):
    """Simulates the hardware: heat pulses, fan cooling and the firmware's hysteresis logic."""

    def __init__(self, out: queue.Queue, interval: float = 1.0):
        super().__init__(daemon=True)
        self.out, self.interval = out, interval
        self._stop = threading.Event()

    def run(self) -> None:
        self.out.put(("status", "Demo mode - simulated data"))
        temp, fan_on, heating_left, ambient = 24.5, False, 0, 24.0
        while not self._stop.is_set():
            if heating_left == 0 and random.random() < 0.06:
                heating_left = random.randint(4, 9)  # someone holds a heat source near the NTC
            if heating_left:
                temp = min(temp + random.uniform(2.0, 5.0), 58.0)
                heating_left -= 1
            else:
                rate = 0.12 if fan_on else 0.04  # the fan cools the sensor faster
                temp -= (temp - ambient) * rate
            temp += random.uniform(-0.05, 0.05)

            # Quantise through the 10-bit ADC exactly as the Arduino would.
            adc = min(max(round(tm.celsius_to_adc(temp)), 1), tm.ADC_MAX - 1)
            shown = round(tm.adc_to_celsius(adc), 2)
            fan_on = tm.next_fan_state(shown, fan_on)
            line = f"{shown:.2f},{int(fan_on)}"
            self.out.put(("data", (shown, fan_on), line))
            self._stop.wait(self.interval)

    def stop(self) -> None:
        self._stop.set()


# ---- UI ------------------------------------------------------------------------
class Card(tk.Frame):
    """Rounded-look card with a coloured accent bar on the left."""

    def __init__(self, master, accent: str | None = None, **kw):
        super().__init__(master, bg=CARD, **kw)
        if accent:
            self.bar = tk.Frame(self, bg=accent, width=4)
            self.bar.pack(side="left", fill="y", pady=10)
        self.body = tk.Frame(self, bg=CARD)
        self.body.pack(side="left", fill="both", expand=True, padx=22, pady=16)

    def set_accent(self, color: str) -> None:
        self.bar.configure(bg=color)


class Dashboard:
    def __init__(self, root: tk.Tk, source: threading.Thread, events: queue.Queue,
                 port_label: str, history: int, log_path: Path | None):
        self.root, self.source, self.events = root, source, events
        self.temps: deque[float] = deque(maxlen=history)
        self.last_data_time = 0.0
        self.log_file = self.log_writer = None
        if log_path:
            new = not log_path.exists()
            self.log_file = log_path.open("a", newline="")
            self.log_writer = csv.writer(self.log_file)
            if new:
                self.log_writer.writerow(["timestamp", "temperature_c", "fan_state"])

        root.title("THERMOCOOL - Intelligent Cooling System")
        root.configure(bg=BG)
        scale = max(root.winfo_fpixels("1i") / 96.0, 1.0)  # follow OS display scaling
        root.geometry(f"{int(1120 * scale)}x{int(760 * scale)}")
        root.minsize(int(920 * scale), int(660 * scale))

        family = self._pick_font()
        f = lambda size, weight="normal": tkfont.Font(family=family, size=size, weight=weight)
        self.f_tiny, self.f_small = f(9), f(10)
        self.f_title, self.f_value, self.f_big = f(15), f(26), f(30)

        outer = tk.Frame(root, bg=BG)
        outer.pack(fill="both", expand=True, padx=22, pady=(20, 8))

        # Header
        header = Card(outer)
        header.pack(fill="x")
        left = tk.Frame(header.body, bg=CARD)
        left.pack(side="left")
        tk.Label(left, text="ARDUINO UNO | REAL-TIME MONITORING", font=self.f_tiny,
                 fg=CYAN, bg=CARD).pack(anchor="w")
        tk.Label(left, text="THERMOCOOL", font=self.f_big, fg=TEXT, bg=CARD).pack(anchor="w")
        tk.Label(header.body, text="INTELLIGENT COOLING SYSTEM", font=self.f_small,
                 fg=MUTED, bg=CARD).pack(side="left", padx=40, pady=(22, 0))
        live = tk.Frame(header.body, bg=CARD)
        live.pack(side="right")
        self.live_dot = tk.Label(live, text="●", font=self.f_title, fg=MUTED, bg=CARD)
        self.live_dot.pack(side="left")
        self.live_text = tk.Label(live, text="WAITING", font=self.f_small, fg=TEXT, bg=CARD)
        self.live_text.pack(side="left", padx=(6, 10))

        # Stat cards
        stats = tk.Frame(outer, bg=BG)
        stats.pack(fill="x", pady=20)
        for i in range(3):
            stats.columnconfigure(i, weight=1, uniform="stats")
        self.temp_card, self.temp_value = self._stat(stats, 0, "LIVE TEMPERATURE", "-- C",
                                                     "10K NTC SENSOR", CYAN)
        self.fan_card, self.fan_value = self._stat(stats, 1, "FAN STATUS", "--",
                                                   "AUTOMATIC CONTROL", GREEN)
        self._stat(stats, 2, "CONTROL MODE", "AUTOMATIC", "ARDUINO CONTROL", PURPLE)

        # Bottom row: graph + cooling logic
        bottom = tk.Frame(outer, bg=BG)
        bottom.pack(fill="both", expand=True)
        bottom.columnconfigure(0, weight=2)
        bottom.columnconfigure(1, weight=1)
        bottom.rowconfigure(0, weight=1)

        graph_card = Card(bottom)
        graph_card.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        tk.Label(graph_card.body, text="TEMPERATURE HISTORY", font=self.f_title,
                 fg=TEXT, bg=CARD).pack(anchor="w")
        tk.Label(graph_card.body, text="Live sensor readings (C)", font=self.f_tiny,
                 fg=MUTED, bg=CARD).pack(anchor="w")
        self.canvas = tk.Canvas(graph_card.body, bg=CARD, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, pady=(10, 0))
        self.canvas.bind("<Configure>", lambda _e: self._draw_graph())

        logic = Card(bottom)
        logic.grid(row=0, column=1, sticky="nsew")
        b = logic.body
        tk.Label(b, text="COOLING LOGIC", font=self.f_title, fg=TEXT, bg=CARD).pack(anchor="w")
        tk.Label(b, text="FAN TURNS ON AT", font=self.f_tiny, fg=MUTED, bg=CARD).pack(anchor="w", pady=(22, 0))
        tk.Label(b, text=f"{tm.TEMP_ON:g} C", font=self.f_value, fg=ORANGE, bg=CARD).pack(anchor="w")
        tk.Frame(b, bg=GRID, height=1).pack(fill="x", pady=14)
        tk.Label(b, text="FAN TURNS OFF AT", font=self.f_tiny, fg=MUTED, bg=CARD).pack(anchor="w")
        tk.Label(b, text=f"{tm.TEMP_OFF:g} C", font=self.f_value, fg=BLUE, bg=CARD).pack(anchor="w")
        tk.Label(b, text=f"{tm.HYSTERESIS:g} C hysteresis prevents\nrapid fan switching.",
                 font=self.f_small, fg=MUTED, bg=CARD, justify="left").pack(anchor="w", pady=(16, 0))
        self.last_line = tk.Label(b, text="LAST DATA: --", font=self.f_tiny, fg=MUTED, bg=CARD)
        self.last_line.pack(anchor="w", side="bottom")

        # Footer
        self.footer = tk.Label(root, text=f"ARDUINO UNO | A0: NTC | D9: FAN DRIVER | {port_label}",
                               font=self.f_tiny, fg=MUTED, bg=BG)
        self.footer.pack(anchor="w", padx=24, pady=(0, 10))
        self.port_label = port_label

        root.protocol("WM_DELETE_WINDOW", self.close)
        self.source.start()
        self.root.after(REFRESH_MS, self._poll)

    # -- helpers --
    @staticmethod
    def _pick_font() -> str:
        available = set(tkfont.families())
        for name in ("Segoe UI", "Inter", "SF Pro Display", "Helvetica Neue", "DejaVu Sans"):
            if name in available:
                return name
        return "TkDefaultFont"

    def _stat(self, parent, col, title, value, caption, accent):
        card = Card(parent, accent=accent)
        card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 10, 0 if col == 2 else 10))
        tk.Label(card.body, text=title, font=self.f_tiny, fg=MUTED, bg=CARD).pack(anchor="w")
        val = tk.Label(card.body, text=value, font=self.f_value, fg=TEXT, bg=CARD)
        val.pack(anchor="w", pady=8)
        cap = tk.Label(card.body, text=caption, font=self.f_tiny, fg=accent, bg=CARD)
        cap.pack(anchor="w")
        card.caption = cap
        return card, val

    # -- event loop --
    def _poll(self) -> None:
        got_data = False
        while True:
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            kind = event[0]
            if kind == "data":
                (temp, fan_on), line = event[1], event[2]
                self._on_reading(temp, fan_on, line)
                got_data = True
            elif kind == "error":
                self.footer.configure(text=f"ARDUINO UNO | A0: NTC | D9: FAN DRIVER | {event[1]}", fg=PINK)
            elif kind == "status":
                self.footer.configure(text=f"ARDUINO UNO | A0: NTC | D9: FAN DRIVER | {self.port_label}",
                                      fg=MUTED)
        if got_data:
            self._draw_graph()
        stale = time.monotonic() - self.last_data_time > 3.0
        self.live_dot.configure(fg=MUTED if stale else GREEN)
        self.live_text.configure(text="NO DATA" if stale else "LIVE DATA")
        self.root.after(REFRESH_MS, self._poll)

    def _on_reading(self, temp: float, fan_on: bool, line: str) -> None:
        self.last_data_time = time.monotonic()
        self.temps.append(temp)
        self.temp_value.configure(text=f"{temp:.2f} C")
        color = GREEN if fan_on else PINK
        self.fan_value.configure(text="RUNNING" if fan_on else "STOPPED")
        self.fan_card.set_accent(color)
        self.fan_card.caption.configure(fg=color)
        self.last_line.configure(text=f"LAST DATA: {line}")
        if self.log_writer:
            self.log_writer.writerow([datetime.now().isoformat(timespec="seconds"), f"{temp:.2f}", int(fan_on)])
            self.log_file.flush()

    def _draw_graph(self) -> None:
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 50 or h < 50:
            return
        left, right, top, bottom = 34, w - 8, 10, h - 14
        # Fixed 0-60 C scale like the original; grows in 15 C steps if readings go higher.
        y_max = max(60, math.ceil(max(self.temps, default=0) / 15) * 15)
        y = lambda v: bottom - (v / y_max) * (bottom - top)

        for v in range(0, y_max + 1, 15):
            c.create_line(left, y(v), right, y(v), fill=GRID)
            c.create_text(left - 8, y(v), text=str(v), fill=MUTED, font=self.f_tiny, anchor="e")
        c.create_line(left, y(tm.TEMP_ON), right, y(tm.TEMP_ON), fill=ORANGE, dash=(6, 4))
        c.create_line(left, y(tm.TEMP_OFF), right, y(tm.TEMP_OFF), fill=BLUE, dash=(6, 4))

        if len(self.temps) >= 2:
            step = (right - left) / (self.temps.maxlen - 1)
            pts = []
            for i, t in enumerate(self.temps):
                pts += [left + i * step, y(t)]
            c.create_line(*pts, fill=CYAN, width=3, smooth=True, capstyle="round", joinstyle="round")

    def close(self) -> None:
        self.source.stop()
        if self.log_file:
            self.log_file.close()
        self.root.destroy()


# ---- Entry point --------------------------------------------------------------
def list_ports() -> None:
    try:
        from serial.tools import list_ports as lp
    except ImportError:
        sys.exit("pyserial is not installed: pip install -r requirements.txt")
    ports = list(lp.comports())
    if not ports:
        print("No serial ports found. Is the Arduino plugged in?")
    for p in ports:
        print(f"{p.device:<15} {p.description}")


def main() -> None:
    ap = argparse.ArgumentParser(description="THERMOCOOL real-time cooling dashboard")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--port", help="serial port of the Arduino, e.g. COM7 or /dev/ttyACM0")
    src.add_argument("--demo", action="store_true", help="run with simulated data (no hardware)")
    src.add_argument("--list-ports", action="store_true", help="list available serial ports and exit")
    ap.add_argument("--baud", type=int, default=9600, help="baud rate (default: 9600)")
    ap.add_argument("--history", type=int, default=120, help="number of readings on the graph (default: 120)")
    ap.add_argument("--log", type=Path, help="append readings to this CSV file")
    args = ap.parse_args()

    if args.list_ports:
        list_ports()
        return

    events: queue.Queue = queue.Queue()
    if args.demo:
        source, label = DemoSource(events, interval=0.5), "DEMO"
    else:
        source, label = SerialSource(args.port, args.baud, events), args.port

    if sys.platform == "win32":  # crisp text on high-DPI Windows displays
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    root = tk.Tk()
    Dashboard(root, source, events, label, max(args.history, 2), args.log)
    root.mainloop()


if __name__ == "__main__":
    main()
