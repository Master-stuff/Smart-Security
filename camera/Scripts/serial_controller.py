import serial
import time
import threading

class GateSerialController:
    def __init__(self, port='COM3', baudrate=9600, timeout=1):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None
        self.connected = False
        
        # We start the connection in a non-blocking way or try once
        self.connect()

    def connect(self):
        try:
            # Adjust the COM port based on your system (e.g., COM3 on Windows, /dev/ttyACM0 on Linux)
            self.ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
            time.sleep(2)  # Wait for Arduino to reset after serial connection
            self.connected = True
            print(f"🔌 Connected to Arduino on {self.port}")
        except Exception as e:
            print(f"⚠️ Serial Connection Failed on {self.port}: {e}")
            self.connected = False

    def _send_command(self, command: bytes, label: str):
        if self.connected and self.ser:
            try:
                self.ser.write(command)
                print(f"⚙️ Sent {label} command to Gate")
                return True
            except Exception as e:
                print(f"⚠️ Failed to send command to gate: {e}")
                self.connect()
        else:
            print(f"⚠️ Cannot send {label}: Arduino not connected. Retrying connection...")
            self.connect()
            if self.connected and self.ser:
                try:
                    self.ser.write(command)
                    print(f"⚙️ Sent {label} command to Gate after reconnect")
                    return True
                except Exception as e:
                    pass
        return False

    def open_gate(self):
        self._send_command(b"OPEN\n", "OPEN")

    def deny_access(self):
        self._send_command(b"DENY\n", "DENY")

    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("🔌 Serial connection closed safely")
            self.connected = False
