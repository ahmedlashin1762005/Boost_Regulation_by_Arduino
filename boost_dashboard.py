"""
============================================================================
 Project     : Closed-Loop DC-DC Boost Regulator - Live Oscilloscope
 File        : boost_dashboard.py
 Author      : Ahmed Diaa Lashin
 Department  : Electronics & Communications Engineering (3rd Year)
 University  : Al-Azhar University
 Date        : December 2026
============================================================================
"""


import csv
import math
import time
from collections import deque

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import serial
import serial.tools.list_ports

COM_PORT = "AUTO"  # ضع رقم البورت مثل "COM5" أو اتركه "AUTO" للاكتشاف التلقائي
BAUD_RATE = 115200
WINDOW_POINTS = 200  # عدد النقاط المعروضة (200 نقطة * 50ms = آخر 10 ثواني)
DEMO_MODE = True    # غيّرها إلى True لو عايز تجرب الداشبورد بدون توصيل الأردوينو

FAULT_LABELS = {
    0: ("NORMAL (REGULATING)", "#00e676"),
    1: ("LOW VOLT - NO REGULATION", "#ff5252"),
    2: ("HIGH VOLT - NO REGULATION", "#ff5252"),
    3: ("HIGH VOUT - NO REGULATION", "#ff5252"),
}


def find_arduino_port():
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        return None
    for p in ports:
        desc = (p.description or "").lower()
        if any(k in desc for k in ("arduino", "ch340", "usb", "acm", "serial")):
            return p.device
    return ports[0].device


t_buf = deque(maxlen=WINDOW_POINTS)
vin_buf = deque(maxlen=WINDOW_POINTS)
vout_buf = deque(maxlen=WINDOW_POINTS)
duty_buf = deque(maxlen=WINDOW_POINTS)
err_buf = deque(maxlen=WINDOW_POINTS)

ser = None
log_file = open("boost_log.csv", "w", newline="", encoding="utf-8")
csv_writer = csv.writer(log_file)
csv_writer.writerow(["Time_s", "Vin_V", "Vout_V", "Duty_pct", "Error_V", "FaultCode"])

if not DEMO_MODE:
    port_name = find_arduino_port() if COM_PORT == "AUTO" else COM_PORT
    if not port_name:
        available = [p.device for p in serial.tools.list_ports.comports()]
        raise RuntimeError(
            f"لم يتم العثور على الأردوينو. البورتات المتاحة: {available}. "
            "وصل الأردوينو أو فعّل DEMO_MODE = True للتجربة."
        )
    print(f"Connecting to {port_name} at {BAUD_RATE} baud...")
    ser = serial.Serial(port_name, BAUD_RATE, timeout=0.05)
    time.sleep(2.0)
    ser.reset_input_buffer()

plt.style.use("dark_background")
fig = plt.figure(figsize=(12, 8.8))
fig.canvas.manager.set_window_title("Boost Regulator Live Oscilloscope")
fig.patch.set_facecolor("#0d1117")

gs = fig.add_gridspec(5, 1, height_ratios=[0.55, 1.8, 1.2, 1.1, 1.1], hspace=0.45)

ax_kpi = fig.add_subplot(gs[0])
ax_kpi.set_facecolor("#161b22")
ax_kpi.set_xticks([])
ax_kpi.set_yticks([])
for spine in ax_kpi.spines.values():
    spine.set_color("#30363d")

kpi_text = ax_kpi.text(
    0.02, 0.5, "Waiting for Arduino data...",
    fontsize=11, fontweight="bold", color="#e6edf3", va="center", ha="left",
    family="monospace",
)
status_text = ax_kpi.text(
    0.98, 0.5, "STATUS: --",
    fontsize=11, fontweight="bold", color="#00e676", va="center", ha="right",
    family="monospace",
)

ax_v = fig.add_subplot(gs[1])
ax_d = fig.add_subplot(gs[2], sharex=ax_v)
ax_pwm = fig.add_subplot(gs[3])
ax_e = fig.add_subplot(gs[4], sharex=ax_v)

for ax in (ax_v, ax_d, ax_pwm, ax_e):
    ax.set_facecolor("#0b0f14")
    ax.grid(True, color="#21262d", linestyle="--", linewidth=0.8)

line_vin, = ax_v.plot([], [], color="#ffb300", linewidth=1.8, label="Vin (V)")
line_vout, = ax_v.plot([], [], color="#00e5ff", linewidth=2.2, label="Vout (V)")
ax_v.axhline(15.0, color="#00e676", linestyle=":", linewidth=1.3, label="Target (15.0V)")
ax_v.set_ylabel("Voltage (V)", color="#e6edf3")
ax_v.set_ylim(0, 20)
ax_v.set_title("CH1 & CH2: Input / Output Voltage Scope", loc="left", fontsize=10, color="#8b949e")
ax_v.legend(loc="upper left", ncol=3, frameon=False, fontsize=9)

line_duty, = ax_d.plot([], [], color="#d500f9", linewidth=2.0, label="Duty Cycle (%)")
ax_d.axhline(80.0, color="#ff5252", linestyle=":", linewidth=1.2, label="Max Limit (80%)")
ax_d.set_ylabel("Duty (%)", color="#e6edf3")
ax_d.set_ylim(0, 100)
ax_d.set_title("CH3: Duty Cycle (%) Over Time", loc="left", fontsize=10, color="#8b949e")
ax_d.legend(loc="upper left", ncol=2, frameon=False, fontsize=9)

line_pwm, = ax_pwm.plot([], [], color="#76ff03", linewidth=2.0, label="PWM Pin 9 (0-5V)")
ax_pwm.set_ylabel("PWM (V)", color="#e6edf3")
ax_pwm.set_xlabel("Cycle Time (us) - 2 Periods @ 50 kHz", color="#8b949e", fontsize=8)
ax_pwm.set_xlim(0, 40)
ax_pwm.set_ylim(-0.5, 5.8)
pwm_title = ax_pwm.set_title(
    "CH4: Live PWM Square Wave (50 kHz) | Duty: 0.0%  Ton: 0.0 us  Toff: 20.0 us",
    loc="left", fontsize=10, color="#8b949e",
)

line_err, = ax_e.plot([], [], color="#ff6e40", linewidth=1.8, label="PI Error (15V - Vout)")
ax_e.axhline(0.0, color="#8b949e", linestyle="-", linewidth=1.0)
ax_e.set_ylabel("Error (V)", color="#e6edf3")
ax_e.set_xlabel("Time (s)", color="#e6edf3")
ax_e.set_ylim(-5, 12)
ax_e.set_title("CH5: Closed-Loop PI Error", loc="left", fontsize=10, color="#8b949e")
ax_e.legend(loc="upper left", frameon=False, fontsize=9)

demo_start = time.time()


def build_pwm_wave(duty_pct):
    period_us = 20.0  # 1 / 50 kHz = 20 us
    duty_clamped = max(0.0, min(100.0, duty_pct))
    t_on = (duty_clamped / 100.0) * period_us
    if duty_clamped <= 0.1:
        return [0.0, 40.0], [0.0, 0.0], 0.0
    if duty_clamped >= 99.9:
        return [0.0, 40.0], [5.0, 5.0], period_us
    xs = [0.0, 0.0, t_on, t_on, period_us, period_us, period_us + t_on, period_us + t_on, 40.0]
    ys = [0.0, 5.0, 5.0, 0.0, 0.0, 5.0, 5.0, 0.0, 0.0]
    return xs, ys, t_on


def read_latest_sample():
    if DEMO_MODE:
        t = time.time() - demo_start
        vin = 5.0 + 0.15 * math.sin(t * 0.8)
        vout = 15.0 * (1.0 - math.exp(-t * 2.5)) + 0.12 * math.sin(t * 4.0)
        duty = 66.7 + 1.5 * math.sin(t * 2.0)
        err = 15.0 - vout
        return (t, vin, vout, duty, err, 0)

    latest = None
    while ser.in_waiting > 0:
        raw = ser.readline().decode("utf-8", errors="ignore").strip()
        if not raw:
            continue
        parts = raw.split(",")
        if len(parts) == 6:
            try:
                t = float(parts[0])
                vin = float(parts[1])
                vout = float(parts[2])
                duty = float(parts[3])
                err = float(parts[4])
                fault = int(parts[5])
                latest = (t, vin, vout, duty, err, fault)
                csv_writer.writerow(latest)
            except ValueError:
                continue
    return latest


def update(_frame):
    sample = read_latest_sample()
    if sample is None:
        return line_vin, line_vout, line_duty, line_pwm, line_err, kpi_text, status_text

    t, vin, vout, duty, err, fault = sample
    if DEMO_MODE:
        csv_writer.writerow(sample)

    t_buf.append(t)
    vin_buf.append(vin)
    vout_buf.append(vout)
    duty_buf.append(duty)
    err_buf.append(err)

    line_vin.set_data(t_buf, vin_buf)
    line_vout.set_data(t_buf, vout_buf)
    line_duty.set_data(t_buf, duty_buf)
    line_err.set_data(t_buf, err_buf)

    px, py, t_on = build_pwm_wave(duty)
    line_pwm.set_data(px, py)
    pwm_title.set_text(
        f"CH4: Live PWM Square Wave (50 kHz) | Duty: {duty:.1f}%  Ton: {t_on:.1f} us  Toff: {20.0 - t_on:.1f} us"
    )

    if len(t_buf) >= 2:
        xmin, xmax = t_buf[0], max(t_buf[-1], t_buf[0] + 1.0)
        ax_v.set_xlim(xmin, xmax)

    label, color = FAULT_LABELS.get(fault, ("UNKNOWN", "#ffb300"))
    kpi_text.set_text(
        f"Vin: {vin:5.2f} V  |  Vout: {vout:5.2f} V  |  "
        f"Duty: {duty:5.1f}%  |  Err: {err:+5.2f} V"
    )
    status_text.set_text(label)
    status_text.set_color(color)

    return line_vin, line_vout, line_duty, line_pwm, line_err, kpi_text, status_text


ani = FuncAnimation(fig, update, interval=40, blit=False, cache_frame_data=False)

try:
    plt.show()
finally:
    if ser is not None and ser.is_open:
        ser.close()
    log_file.close()
    print("Data saved to boost_log.csv")
