from flask import Flask, render_template, Response, jsonify, request
from scanner import ALPRScanner
import db
import threading
import cv2
import time
from hardware import GateController

app = Flask(__name__)

# System initialization
db.setup()
arduino = GateController(simulate=False)
scanner = ALPRScanner(arduino_controller=arduino)

# Start background capture
threading.Thread(target=scanner.start_scanning, daemon=True).start()

def gen_frames():
    """Generator for MJPEG video stream."""
    while True:
        frame = scanner.read_frame()
        if frame is not None:
            ret, buffer = cv2.imencode('.jpg', frame)
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        time.sleep(0.05)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/status')
def get_status():
    with scanner.lock:
        return jsonify(scanner.last_result)

@app.route('/api/history')
def get_history():
    return jsonify(db.fetch_history())

@app.route('/api/stats')
def get_stats():
    return jsonify(db.fetch_stats())

@app.route('/api/authorized', methods=['GET', 'POST', 'DELETE'])
def handle_vip_plates():
    if request.method == 'GET':
        return jsonify(db.fetch_vips())
    
    elif request.method == 'POST':
        data = request.json
        matricule = data.get('matricule')
        if matricule:
            success = db.add_vip(matricule)
            return jsonify({"success": success})
        return jsonify({"success": False}), 400
        
    elif request.method == 'DELETE':
        matricule = request.args.get('matricule')
        if matricule:
            db.remove_vip(matricule)
            return jsonify({"success": True})
        return jsonify({"success": False}), 400

@app.route('/api/arduino/test', methods=['POST'])
def test_arduino():
    data = request.json or {}
    command = data.get('command', 'SCAN')
    success = arduino.send_command(command)
    return jsonify({"success": success, "command": command})

@app.route('/api/arduino/status')
def get_arduino_status():
    status = arduino.get_status()
    return jsonify({"status": status, "connected": arduino.serial_conn is not None})

if __name__ == '__main__':
    print("\n--- ALPR DASHBOARD SERVER STARTED ---")
    print("Access at: http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
