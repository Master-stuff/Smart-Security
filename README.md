# 🚀 ALPR Neural · Automated License Plate Recognition

A futuristic, high-performance license plate recognition system built with Python, Flask, and YOLOv8. This system features a real-time web dashboard with a "Neural" aesthetic, automated detection history, and a VIP authorization management system.

![Neural Dashboard](https://img.shields.io/badge/UI-Cyberpunk-00f5c8?style=for-the-badge)
![Tech Stack](https://img.shields.io/badge/Stack-Python%20|%20Flask%20|%20YOLOv8-7b5cff?style=for-the-badge)

## ✨ Key Features

- **Live Video Stream**: Real-time MJPEG feed directly in your browser.
- **Neural Inference Engine**: High-accuracy, dual-YOLOv8 architecture for plate detection and character OCR (Arabic character support).
- **Confidence Tracking**: Real-time probability scoring for every detection.
- **Smart History**: Persistent logs of every vehicle including timestamps, parsed text, and recognition confidence.
- **VIP Management**: Add or remove authorized plates directly from the dashboard.
- **Hardware Integration**: Real-time Arduino feedback with LED indicators for authorized/unauthorized access and gate control.
- **Persistence**: SQLite-backed storage for authorized lists and scanning history.

## 🛠️ Tech Stack

- **Backend**: Python 3.10+, Flask
- **Vision**: OpenCV
- **AI Models**: Ultralytics YOLOv8 (PyTorch based)
- **Database**: SQLite3
- **Hardware**: Arduino (Serial Communication via `pyserial`)
- **Frontend**: HTML, Vanilla JS, Space Grotesk Typography, Futuristic CSS

## 🏁 Quick Start

### 1. Installation

Ensure you have Python 3.10+ installed. It is recommended to use a virtual environment. Install the required dependencies:

```bash
pip install flask opencv-python ultralytics torch torchvision pyserial
```

*Note: The system requires the custom trained YOLO models (`best.pt` and `best_ocr.pt`) to be present in the root directory.*

### 2. Configuration

The system is configured to use a remote IP camera (like DroidCam) by default. If you are using a different camera or a local webcam, you can adjust this in `scanner.py`:

```python
# Change the URL to your IP camera stream or use 0 for local webcam
url_camera = "http://100.72.66.91:4747/video" 
self.cap = cv2.VideoCapture(url_camera)
```

### 3. Hardware Setup (Optional)

To use the physical barrier and LED feedback system:
1.  **Wiring**: 
    - **Pin 8**: Connect to a "Scan/Detection" LED.
    - **Pin 12**: Connect to an "Authorized/Gate Open" LED.
2.  **Arduino Code**: Upload the sketch located in `arduino_code/arduino_led_test/arduino_led_test.ino` to your Arduino board.
3.  **Connection**: The system will automatically attempt to find the Arduino COM port on startup.

### 4. Launching the System

Start the Flask backend and AI pipeline:

```bash
python main.py
```

Open your browser and navigate to:
**[http://localhost:5000](http://localhost:5000)**

## 📂 Project Structure

- `main.py`: The Flask server, API endpoints, and main application entry point.
- `scanner.py`: The ALPR recognition engine containing the dual-YOLO logic and camera thread.
- `db.py`: Handles SQLite persistence, VIP management, and scan history.
- `hardware.py`: Logic for establishing serial communication with the Arduino.
- `templates/index.html`: The futuristic "Neural" web dashboard.
- `arduino_code/`: Contains the `.ino` sketch to flash to your Arduino board.
- `plates.db`: Local database file (generated automatically on first run).
- `best.pt`: YOLOv8 model for detecting the license plate bounds.
- `best_ocr.pt`: YOLOv8 model for character reading within the plate bounds.

## 📡 API Reference

The backend exposes several REST API endpoints used by the dashboard:

- `GET /api/status`: Returns the latest scan result and confidence score.
- `GET /api/history`: Returns the history log of recent vehicle scans.
- `GET /api/stats`: Returns global statistics (total scans, authorized count, average confidence).
- `GET / POST / DELETE /api/authorized`: Manage the VIP authorized plates list.
- `GET /api/arduino/status`: Check the connection status of the hardware controller.

## ⚠️ Important Note
By default, the system attempts to run on the GPU (`cuda`) if a compatible NVIDIA GPU is found. If no GPU is found, it will automatically fallback to the `cpu`. Running on CPU may result in lower framerates during OCR inference.

---
*Created with ❤️ for Advanced ALPR Projects.*
