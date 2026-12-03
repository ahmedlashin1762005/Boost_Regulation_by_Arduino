# Closed-Loop DC-DC Boost Regulator (Arduino Uno + Live Python Oscilloscope)

> **Author:** Ahmed Diaa Lashin  
> **Department:** Electronics & Communications Engineering — 3rd Year  
> **University:** Al-Azhar University  
> **Date:** December 2026

A closed-loop **DC-DC Boost Regulator** built around an **Arduino Uno** that steps up a variable DC input (`4.0 V – 13.5 V`) to a regulated **`15.0 V`** output at **`50 kHz`**. The system features a fixed-interval **PI controller** with anti-windup, **UVLO/OVP protection with hysteresis**, a **16×2 LCD** status display, and a real-time **Python oscilloscope dashboard** over USB Serial.

## Key Specifications

| Parameter | Value | 
| ----- | ----- | 
| **Target Output Voltage (`V_TARGET`)** | `15.0 V` | 
| **Safe Input Voltage Range** | `4.0 V – 13.5 V` (Recovery: `4.5 V – 13.0 V`) | 
| **Output Over-Voltage Limit (`VOUT_MAX_OV`)** | `16.5 V` (Recovery: `15.5 V`) | 
| **Switching Frequency (`f_sw`)** | `50 kHz` (Timer1 Mode 14, `ICR1 = 319`, Prescaler = `1`) | 
| **Max Duty Cycle Clamp** | `~80%` (`OCR1A <= 255`) | 
| **PI Control Loop Rate** | `500 Hz` (`2000 µs` fixed interval via `micros()`) | 
| **PI Gains (Default)** | `Kp = 1.4`, `Ki = 80.0` | 
| **Voltage Divider Ratio (`Vin` & `Vout`)** | `5.7` (`47 kΩ / 10 kΩ`, up to `28.5 V` max) | 
| **Serial Telemetry Rate** | `115200 baud`, `20 Hz` (`50 ms` CSV packets) | 

## Hardware & Pinout

### Recommended Power Stage Components

* **Inductor (`L1`):** `100 µH` (rated `>= 1 A` saturation current)

* **MOSFET (`Q1`):** Logic-level N-Channel MOSFET (`IRLZ44N` or `IRL540N`, or `IRFZ44N` with a gate driver)

* **Diode (`D1`):** Schottky diode (`1N5819`, `1N5822`, or `SS34`) for low forward drop and fast recovery at `50 kHz`

* **Output Capacitor (`C1`):** `220 µF – 470 µF`, `25 V` low-ESR electrolytic

* **Voltage Dividers (`Vin` & `Vout`):** `47 kΩ` (top) + `10 kΩ` (bottom)

### Arduino Uno Connections

| Arduino Pin | Connection | Function | 
| ----- | ----- | ----- | 
| **D9 (`OC1A`)** | MOSFET Gate | `50 kHz` hardware PWM output | 
| **A0** | Input Voltage Divider | `Vin` sensing (`0–28.5 V` mapped to `0–5 V`) | 
| **A1** | Output Voltage Divider | `Vout` feedback sensing (`0–28.5 V` mapped to `0–5 V`) | 
| **D12, D11, D5, D4, D3, D2** | 16×2 LCD (`RS, E, D4–D7`) | Local live readout & fault alerts | 

## Protection & Control Logic

1. **Averaged ADC Sampling:** Reads 4 consecutive ADC samples per channel to suppress `50 kHz` switching noise.

2. **Closed-Loop PI with Anti-Windup:** Runs every `2 ms` independently of LCD/Serial updates. Integral windup is clamped to `MAX_DUTY / Ki`.

3. **Fault Protection with Hysteresis:**

   * **`Vin < 4.0 V` (`LOW VOLT`):** Immediately sets `OCR1A = 0` and displays `NO REGULATION!` on the LCD and dashboard until `Vin >= 4.5 V`.

   * **`Vin > 13.5 V` (`HI VOLT`):** Immediately sets `OCR1A = 0` and displays `NO REGULATION!` until `Vin <= 13.0 V`.

   * **`Vout > 16.5 V` (`HI VOLT`):** Emergency shutdown until `Vout <= 15.5 V`.

## Python Live Oscilloscope Dashboard

The companion script `boost_dashboard.py` reads the Arduino's CSV stream (`Time_s, Vin_V, Vout_V, Duty_pct, Error_V, FaultCode`) and displays:

* **Top Telemetry & Status Bar:** Real-time `Vin`, `Vout`, `Duty %`, `Error`, and color-coded regulation status (`NORMAL (REGULATING)` / `LOW VOLT - NO REGULATION` / `HIGH VOLT - NO REGULATION`).

* **CH1 & CH2:** `Vin` and `Vout` traces against the `15.0 V` target line.

* **CH3:** `Duty Cycle (%)` trend over time with the `80%` safety limit.

* **CH4:** Live `50 kHz` **PWM Square Wave** (`0–5 V` over 2 cycles = `40 µs`) with real-time `Ton` and `Toff` pulse widths.

* **CH5:** Closed-loop **PI Error (`15.0 V - Vout`)** to inspect transient settling time.

* **Automatic Logging:** Saves every session automatically to `boost_log.csv` on exit.

## Getting Started

### 1. Upload Arduino Firmware

1. Open `boost_regulator_final.ino` in **Arduino IDE**.

2. Select **Tools → Board → Arduino Uno** and your **COM Port**, then click **Upload**.

   * *(For Proteus simulation: click **Sketch → Export Compiled Binary** and load the `.ino.hex` file from `build/arduino.avr.uno/` into the Arduino component).*

### 2. Run the Python Dashboard

Install the required libraries:

```bash
pip install pyserial matplotlib
```

Close the Arduino IDE **Serial Monitor** (to free the COM port), then run:

```bash
python boost_dashboard.py
```

> **Tips:**
>
> * If auto-detection picks a Bluetooth COM port on Windows, set `COM_PORT = "COMx"` (e.g., `"COM5"`) at the top of `boost_dashboard.py`.
>
> * To preview the dashboard UI without hardware attached, set `DEMO_MODE = True` in `boost_dashboard.py`.

## Project Structure

```text
├── boost_regulator_final.ino   # Arduino Uno 50 kHz PI controller + protection + Serial/LCD
├── boost_dashboard.py          # Python live oscilloscope dashboard (pyserial + matplotlib)
├── boost_log.csv               # Auto-generated telemetry log from dashboard sessions
└── README.md                   # Project documentation
```