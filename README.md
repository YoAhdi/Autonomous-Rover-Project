# FieldScout

**A small-scale prototype of an autonomous construction-site delivery vehicle.**

FieldScout is a remote-operated rover that I'm using to test the safety features a full-size autonomous utility vehicle (UTV) would need on a job site: obstacle safety stops, stop-on-signal-loss, remote supervision, and data logging. Phase 2 adds AI person detection so the rover recognizes people, sees them sooner, and gives them extra space.

> **Status:** Phase 1 complete and working · Phase 2 (AI person detection) in progress

![App Screenshot](images/IMG_0261.HEIC)

<img src="images/IMG_0261.HEIC" alt="Project Screenshot" width="500">
---

## Why

On construction sites, a large share of time goes into moving materials rather than installing them. Skilled labor is short, and hauling by hand is slow and causes injuries. An autonomous site vehicle could handle deliveries ("pick up at the laydown yard → drop at Building 2"), but only if it's safe around crews. FieldScout tests those safety layers at small scale first.

---

## What it does (Phase 1)

- **Remote driving over WiFi or USB** from a Python dashboard on my Mac
- **Live telemetry** every 0.1 s: distance to obstacles, battery voltage, and robot status
- **Obstacle safety stop:** forward motion is blocked when anything is closer than **20 cm** (`STOP_OBSTACLE`)
- **Signal-loss stop:** if no command arrives for **0.5 s**, the rover stops (`STOP_SIGNAL`)
- **CSV logging** of every run: time, connection type, command, distance, battery, status

---

## How it works

```
 MacBook (Python dashboard)                 Rover
 ─────────────────────────                  ──────────────────────────────
 Keyboard controls  ── {F} {B} {L} {R} {S} ──▶  ESP32 camera module (WiFi)
                                                        │ serial
 Live readout + CSV  ◀── {distance, battery, status} ── Arduino UNO (C++ firmware)
                                                        │
                                                 Motors · ultrasonic sensor
```

| Part | Role | Language |
|---|---|---|
| Arduino UNO (Elegoo Smart Robot Car V4) | Motor control, sensors, safety stops | C++ |
| ESP32 camera module | WiFi access point, passes commands to the UNO | — |
| MacBook dashboard | Remote control, telemetry display, CSV logging | Python |

---

## Hardware

- Elegoo Smart Robot Car Kit V4.0 with camera (Arduino UNO + ESP32 camera module, TB6612 motor driver)
- Ultrasonic distance sensor, rechargeable battery pack
- MacBook (USB-C to USB-A adapter for uploading code)

---

## Setup

### 1. Upload the robot firmware
1. Open `firmware/FieldScout_Drive/FieldScout_Drive.ino` in the Arduino IDE.
2. Set the **S1 switch** on the main board to **upload** (the side toward the USB port).
3. Select board **Arduino Uno** and the correct port, then click **Upload**.

### 2. Run the dashboard
Install the dependency:
```bash
pip3 install pyserial
```

**Over USB:**
```bash
python3 fieldscout_dashboard.py
```

**Over WiFi:**
1. Set the **S1 switch** to **cam** (commands only reach the UNO in this position).
2. Join your Mac to the robot's `ELEGOO-...` WiFi network.
3. Run:
```bash
python3 fieldscout_dashboard.py wifi
```
The dashboard connects to the robot at `192.168.4.1`, port `100`.

Logs are saved in `logs/`.

### Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| Upload error: "not in sync" | S1 is on **cam** | Switch S1 to **upload** |
| Dashboard shows data but status stays `WAITING` | S1 is on **upload** | Switch S1 to **cam** |
| "Resource busy" when starting over USB | Arduino IDE / Serial Monitor is holding the port | Close the Arduino IDE, then rerun |

---

## Field tests

Delivery route test: Pickup and Drop-off points 5–10 m apart, with obstacles placed along the route.

| Test | What I measured | Result |
|---|---|---|
| Clear route, no load | Delivery time | _TBD_ |
| Obstacle on route | Stops safely? Stopping distance | _TBD_ |
| With vs. without load | Change in stopping distance | _TBD_ |
| Signal loss mid-route | Stops within 0.5 s? | _TBD_ |
| Battery | Voltage at start vs. end of session | _TBD_ |

Sample logs are in [`logs/`](logs/).

---

## Roadmap

- [x] **Phase 1:** Remote driving, live telemetry, obstacle and signal-loss safety stops, CSV logging
- [ ] **Phase 2:** AI person detection. The rover camera streams to the Mac, where **YOLO** detects people. Person far → keep going; getting close → slow down; very close → stop. The ultrasonic stop stays on as a backup.
- [ ] **Phase 3:** Multi-stop delivery missions ("pick up at A → deliver to B → deliver to C"). Printed AprilTag/ArUco markers for location, A* route planning, and a dashboard button to confirm each drop-off.

### From prototype to full size

| FieldScout prototype | Full-size site UTV |
|---|---|
| Ultrasonic sensor | Lidar + radar |
| Rover-camera YOLO | Multiple cameras detecting workers by hard hat / vest |
| Printed markers | Centimeter-level GPS + lidar |
| Python dashboard | Foreman's tablet app with delivery scheduling |
| Obstacle + signal-loss stops | Certified safety zones, physical e-stop |
| CSV logs | Delivery records tied to the project schedule |

---



