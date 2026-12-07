"""
FieldScout Phase 1 dashboard (runs on the Mac)

- Drive the robot with the arrow keys (Space = stop)
- Shows distance, battery and status live
- Saves every run to a CSV file in a "logs" folder

Two ways to connect:
  USB cable:  python3 fieldscout_dashboard.py
  WiFi:       python3 fieldscout_dashboard.py wifi

Before running:
  1. Upload FieldScout_Drive.ino to the robot (S1 switch on "upload")
  2. Close the Arduino IDE (only one program can use the USB port)
  3. In Terminal, once:  pip3 install pyserial
  For WiFi: S1 switch on "cam", robot power on, Mac joined to the
  robot's "ELEGOO-..." WiFi network.
"""

import csv
import os
import socket
import sys
import time
from datetime import datetime
import tkinter as tk

KEYS = {"Up": "F", "Down": "B", "Left": "L", "Right": "R"}
SEND_EVERY_MS = 100        # send the current command 10 times a second
ROBOT_WIFI_IP = "192.168.4.1"
ROBOT_WIFI_PORT = 100


# --- Connections: both have the same send() / receive() ---

class UsbConnection:
    def __init__(self):
        import serial
        from serial.tools import list_ports
        port = None
        for p in list_ports.comports():
            if "usbserial" in p.device or "usbmodem" in p.device:
                port = p.device
        if port is None:
            raise SystemExit("Robot not found. Is the USB cable plugged in?")
        self.port = serial.Serial(port, 9600, timeout=0)
        time.sleep(2)  # the board restarts when the port opens
        self.name = f"USB ({port})"

    def send(self, text):
        self.port.write(text.encode())

    def receive(self):
        return self.port.read(self.port.in_waiting).decode(errors="ignore")

    def close(self):
        self.port.close()


class WifiConnection:
    def __init__(self):
        try:
            self.sock = socket.create_connection((ROBOT_WIFI_IP, ROBOT_WIFI_PORT), timeout=5)
        except OSError:
            raise SystemExit("Can't reach the robot over WiFi.\n"
                             "Is the robot on, S1 on 'cam', and your Mac on the ELEGOO WiFi?")
        self.sock.setblocking(False)
        self.name = f"WiFi ({ROBOT_WIFI_IP})"
        self.last_heartbeat = 0

    def send(self, text):
        # The camera module drops the connection if we don't send heartbeats
        if time.time() - self.last_heartbeat > 0.5:
            self.sock.sendall(b"{Heartbeat}")
            self.last_heartbeat = time.time()
        self.sock.sendall(text.encode())

    def receive(self):
        try:
            data = self.sock.recv(4096)
        except BlockingIOError:
            return ""
        if data == b"":
            raise ConnectionError("Robot closed the WiFi connection")
        return data.decode(errors="ignore")

    def close(self):
        self.sock.close()


# --- Dashboard window ---

class Dashboard:
    def __init__(self, root, robot):
        self.root = root
        self.robot = robot
        root.title("FieldScout Dashboard")

        self.pressed = []      # arrow keys currently held down
        self.last_press = {}   # when each key was last pressed
        self.buffer = ""
        self.closest = None

        # CSV log, one file per run
        os.makedirs("logs", exist_ok=True)
        filename = datetime.now().strftime("logs/run_%Y-%m-%d_%H-%M-%S.csv")
        self.log_file = open(filename, "w", newline="")
        self.log = csv.writer(self.log_file)
        self.log.writerow(["time_s", "connection", "command", "distance_cm",
                           "battery_v", "status"])
        self.start = time.time()

        # Screen
        big = ("Helvetica", 28, "bold")
        help_text = (f"Connected by {robot.name}\n"
                     f"Arrow keys = drive   Space = stop\n"
                     f"Keep this window selected.   Logging to {filename}")
        tk.Label(root, text=help_text, font=("Helvetica", 13)).pack(pady=10)
        self.distance_label = tk.Label(root, text="Distance: --", font=big)
        self.battery_label = tk.Label(root, text="Battery: --", font=big)
        self.status_label = tk.Label(root, text="Status: --", font=big)
        self.command_label = tk.Label(root, text="Command: S", font=("Helvetica", 18))
        self.closest_label = tk.Label(root, text="Closest: --", font=("Helvetica", 18))
        for label in (self.distance_label, self.battery_label, self.status_label,
                      self.command_label, self.closest_label):
            label.pack(padx=40, pady=6)

        root.bind("<KeyPress>", self.key_down)
        root.bind("<KeyRelease>", self.key_up)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.tick()

    # --- Keyboard ---
    def key_down(self, event):
        if event.keysym == "space":
            self.pressed.clear()
        elif event.keysym in KEYS:
            self.last_press[event.keysym] = time.time()
            if event.keysym not in self.pressed:
                self.pressed.append(event.keysym)

    def key_up(self, event):
        if event.keysym in KEYS:
            released_at = time.time()
            # wait a moment: holding a key can send fake release events
            self.root.after(60, self.maybe_release, event.keysym, released_at)

    def maybe_release(self, key, released_at):
        if self.last_press.get(key, 0) < released_at and key in self.pressed:
            self.pressed.remove(key)

    # --- Main loop, runs every 100 ms ---
    def tick(self):
        command = KEYS[self.pressed[-1]] if self.pressed else "S"
        try:
            self.robot.send("{" + command + "}")
            self.buffer += self.robot.receive()
        except (OSError, ConnectionError):
            self.status_label.config(text="Status: CONNECTION LOST", fg="red")
            return  # stop the loop; the robot stops itself after 0.5 s
        self.command_label.config(text=f"Command: {command}")

        # Pull out each complete {...} message
        while "}" in self.buffer:
            message, self.buffer = self.buffer.split("}", 1)
            if "{" in message:
                self.handle_message(message.split("{")[-1].strip(), command)

        self.root.after(SEND_EVERY_MS, self.tick)

    def handle_message(self, message, command):
        parts = message.split(",")
        if len(parts) != 3:
            return  # ignore anything that isn't a robot report (e.g. Heartbeat)
        distance, battery, status = parts
        try:
            distance_cm = int(distance)
        except ValueError:
            return

        if self.closest is None or distance_cm < self.closest:
            self.closest = distance_cm

        color = "red" if status.startswith("STOP") else "black"
        self.distance_label.config(text=f"Distance: {distance_cm} cm")
        self.battery_label.config(text=f"Battery: {battery} V")
        self.status_label.config(text=f"Status: {status}", fg=color)
        self.closest_label.config(text=f"Closest: {self.closest} cm")

        elapsed = round(time.time() - self.start, 2)
        self.log.writerow([elapsed, self.robot.name.split()[0], command,
                           distance_cm, battery, status])

    def close(self):
        try:
            self.robot.send("{S}")
            self.robot.close()
        except OSError:
            pass
        self.log_file.close()
        self.root.destroy()


if __name__ == "__main__":
    use_wifi = len(sys.argv) > 1 and sys.argv[1].lower() == "wifi"
    robot = WifiConnection() if use_wifi else UsbConnection()
    window = tk.Tk()
    Dashboard(window, robot)
    window.mainloop()