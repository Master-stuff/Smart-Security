from flask import Flask, render_template, Response, jsonify, request
from scanner import ALPRScanner
from db import DatabaseManager
import time
from hardware import GateController

app = Flask(__name__)

# System initialization
db_manager = DatabaseManager()
arduino = GateController(simulate=False)
scanner = ALPRScanner(db_manager=db_manager, arduino_controller=arduino)

# Start the optimized background capture and inference threads
scanner.start_scanning()

def gen_frames():
    """High-performance generator for MJPEG video stream."""
    while True:
        frame_bytes = scanner.get_jpeg_bytes()
        if frame_bytes is not None:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        # Tiny sleep to yield thread control and prevent 100% CPU lock in generator
        time.sleep(0.01)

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
    return jsonify(db_manager.fetch_history())

@app.route('/api/stats')
def get_stats():
    return jsonify(db_manager.fetch_stats())

@app.route('/api/authorized', methods=['GET', 'POST', 'DELETE'])
def handle_vip_plates():
    if request.method == 'GET':
        return jsonify(db_manager.fetch_vips())
    
    elif request.method == 'POST':
        data = request.json
        matricule = data.get('matricule')
        if matricule:
            success = db_manager.add_vip(matricule)
            return jsonify({"success": success})
        return jsonify({"success": False}), 400
        
    elif request.method == 'DELETE':
        matricule = request.args.get('matricule')
        if matricule:
            db_manager.remove_vip(matricule)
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
    print("\n--- HIGH-PERFORMANCE ALPR DASHBOARD SERVER STARTED ---")
    print("Access at: http://localhost:5000")
    # threaded=True allows multiple clients to view the ultra-fast MJPEG stream
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
