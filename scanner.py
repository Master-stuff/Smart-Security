import os
import cv2
import re
import time
import threading
import torch
from ultralytics import YOLO

class ALPRScanner:
    def __init__(self, db_manager, arduino_controller=None):
        self.db = db_manager
        self.arduino = arduino_controller
        
        # ================== ⚙️ GPU CONFIGURATION ==================
        os.environ["CUDA_VISIBLE_DEVICES"] = "0"
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Starting ALPR system on: {self.device.upper()}")

        # ================== 🧠 LOADING YOLO MODELS ==================
        base_dir = os.path.dirname(os.path.abspath(__file__))

        print("Loading YOLO 1 (Plate Detection)...")
        self.detector = YOLO(os.path.join(base_dir, "best.pt"))
        self.detector.to(self.device)

        print("Loading YOLO 2 (Character Reading OCR)...")
        self.reader = YOLO(os.path.join(base_dir, "best_ocr.pt"))
        self.reader.to(self.device)
        print("AI Ready!")

        # ================== 📖 TRANSLATION DICTIONARY ==================
        self.yolo_classes = [
            '0', '1', '10', '11', '12', '13', '14', '15', '16', '17',
            '18', '19', '2', '20', '3', '4', '5', '6', '7', '8', '9'
        ]
        self.char_map = {
            '10': 'أ', '11': 'ب', '12': 'و', '13': 'د', '14': 'ه',
            '15': 'ج', '16': 'ز', '17': 'ط', '18': 'ي', '19': 'ك', '20': 'ل'
        }

        # ================== 📷 CAMERA CONFIGURATION ==================
        url_camera = "http://100.72.66.91:4747/video"
        self.cap = cv2.VideoCapture(url_camera)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        # ================== ⏱️ STATE & SYNCHRONIZATION ==================
        self.last_scan_time = 0
        self.scan_delay = 3.0  # Prevent scanning the same car for 3 seconds
        self.parking_status = "WAITING FOR VEHICLE..."
        self.status_color = (255, 255, 255)

        self.last_result = {
            "plate": "None",
            "numbers": "",
            "letters": "",
            "status": "Unknown",
            "confidence": 0
        }
        
        self.running = True
        self.lock = threading.Lock()
        
        # Cross-thread communication variables
        self.latest_frame = None
        self.jpeg_buffer = None
        
        # Start background threads
        self._cam_thread = threading.Thread(target=self._camera_worker, daemon=True)
        self._inf_thread = threading.Thread(target=self._inference_worker, daemon=True)

    def parse_plate(self, text):
        """Separates numbers from letters for the dashboard."""
        numbers = "".join(re.findall(r'\d+', text))
        letters = "".join(re.findall(r'[\u0600-\u06FF]+', text))
        return numbers, letters

    def start_scanning(self):
        """Starts the dedicated vision and inference threads."""
        self._cam_thread.start()
        self._inf_thread.start()

    def _camera_worker(self):
        """Dedicated thread to constantly pull the latest frame and prevent buffer lag."""
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                print("Camera connection error.")
                time.sleep(1)
                continue
            
            with self.lock:
                self.latest_frame = frame

    def _inference_worker(self):
        """Dedicated thread for running YOLO models and encoding the JPEG stream."""
        device_arg = 0 if self.device == "cuda" else "cpu"
        
        while self.running:
            with self.lock:
                frame = self.latest_frame
                
            if frame is None:
                time.sleep(0.01)
                continue

            # We create a display frame based on the original
            display_frame = frame.copy()

            try:
                small = cv2.resize(frame, (640, 480))
                
                # --- 1️⃣ PLATE DETECTION (Runs on every frame) ---
                results_plate = self.detector.predict(
                    small, conf=0.5, device=device_arg, verbose=False
                )

                plate_detected = False
                for box in results_plate[0].boxes:
                    if int(box.cls[0]) != 2: 
                        continue
                    
                    plate_detected = True
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    sx, sy = frame.shape[1] / 640, frame.shape[0] / 480
                    x1, x2 = int(x1 * sx), int(x2 * sx)
                    y1, y2 = int(y1 * sy), int(y2 * sy)
                    
                    pad = 10
                    x1, y1 = max(0, x1 - pad), max(0, y1 - pad)
                    x2, y2 = min(frame.shape[1], x2 + pad), min(frame.shape[0], y2 + pad)

                    cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

                    # --- 2️⃣ ANTI-SPAM (Skip heavy OCR if we recently scanned) ---
                    if time.time() - self.last_scan_time < self.scan_delay:
                        continue

                    crop = frame[y1:y2, x1:x2]
                    if crop.size == 0:
                        continue

                    self.last_scan_time = time.time()

                    # --- 3️⃣ CHARACTER READING (Runs ONLY when spam delay passed) ---
                    results_ocr = self.reader.predict(
                        crop, conf=0.4, iou=0.4, device=device_arg, verbose=False
                    )

                    detected_chars = []
                    for char_box in results_ocr[0].boxes:
                        center_x = float(char_box.xyxy[0][0])
                        class_id = int(char_box.cls[0])
                        class_name = self.yolo_classes[class_id]
                        detected_chars.append((center_x, self.char_map.get(class_name, class_name)))

                    # --- 4️⃣ PLATE TEXT RECONSTRUCTION ---
                    if detected_chars:
                        detected_chars.sort(key=lambda item: item[0])
                        plate_text = "".join([item[1] for item in detected_chars])
                        
                        numbers, letters = self.parse_plate(plate_text)
                        confs = [float(cb.conf[0]) for cb in results_ocr[0].boxes]
                        conf = int((sum(confs) / len(confs)) * 100) if confs else 0

                        # Database verification
                        is_vip = self.db.is_vip(plate_text)
                        status = "Authorized" if is_vip else "Unauthorized"

                        if self.arduino:
                            self.arduino.flash_scan_led()

                        if is_vip:
                            self.parking_status = "ACCESS AUTHORIZED - BARRIER OPEN"
                            self.status_color = (0, 255, 0)
                            if self.arduino:
                                self.arduino.open_gate()
                        else:
                            self.parking_status = "ACCESS DENIED - UNKNOWN PLATE"
                            self.status_color = (0, 0, 255)

                        self.db.log_scan(plate_text, numbers, letters, status, conf)

                        with self.lock:
                            self.last_result = {
                                "plate": plate_text,
                                "numbers": numbers,
                                "letters": letters,
                                "status": status,
                                "confidence": conf
                            }

                if not plate_detected and (time.time() - self.last_scan_time > 5.0):
                    # Reset UI if no plate seen for 5 seconds
                    self.parking_status = "WAITING FOR VEHICLE..."
                    self.status_color = (255, 255, 255)

            except Exception as e:
                pass 

            # --- 5️⃣ RENDER & ENCODE ---
            cv2.putText(display_frame, self.parking_status, (10, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, self.status_color, 2)
            
            # Encode to JPEG once per frame here, instead of in Flask route
            ret, buffer = cv2.imencode('.jpg', display_frame)
            if ret:
                with self.lock:
                    self.jpeg_buffer = buffer.tobytes()

            time.sleep(0.01) # Yield to other threads

    def get_jpeg_bytes(self):
        """Returns the pre-encoded JPEG bytes for high-performance streaming."""
        with self.lock:
            return self.jpeg_buffer

    def stop(self):
        self.running = False
        self.cap.release()