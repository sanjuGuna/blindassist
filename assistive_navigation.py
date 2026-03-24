import cv2
import threading
import time
import serial
import pyttsx3
import numpy as np
import re
import queue
from ultralytics import YOLO

# ==========================================
# CONFIGURATION
# ==========================================

# Mobile Camera
MOBILE_CAMERA_URL = "http://100.99.197.52:8080/video"  # change if needed

# ESP32 Serial
SERIAL_PORT = "COM5"
SERIAL_BAUD = 115200

# Voice
SPEECH_COOLDOWN = 2.5

# Object categories
DANGER_OBJECTS = {'person','car','bus','truck','bicycle','motorcycle'}
INDOOR_OBSTACLES = {'chair','table','couch','bed'}
IGNORE_OBJECTS = {'bottle','cup','keyboard','mouse'}

# ==========================================
# SENSOR READER
# ==========================================
class SensorReader:
    def __init__(self, port, baud):
        self.distance = 999
        self.ser = None
        self.port = port
        self.baud = baud
        self.running = True
        self.connect()

        threading.Thread(target=self.read_loop, daemon=True).start()

    def connect(self):
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=1)
            print(f"[INFO] Connected to ESP32 on {self.port}")
        except:
            print("[WARNING] Serial not connected")

    def read_loop(self):
        while self.running:
            try:
                if self.ser and self.ser.in_waiting > 0:
                    data = self.ser.readline().decode(errors='ignore').strip()
                    if data:
                        # Extract digits even if there's text (e.g. "Distance: 20 cm")
                        nums = re.findall(r'\d+', data)
                        if nums:
                            self.distance = int(nums[0])
            except:
                pass
            time.sleep(0.01)

    def get_distance(self):
        return self.distance

    def get_category(self):
        d = self.distance
        if d < 50: return "very close"
        elif d <= 100: return "near"
        else: return "far"

# ==========================================
# VOICE SYSTEM
# ==========================================
class Voice:
    def __init__(self):
        self.last_msg = ""
        self.last_time = 0
        self.q = queue.Queue()
        # Run TTS engine in a dedicated thread to prevent crashes
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        engine = pyttsx3.init()
        engine.setProperty('rate', 150)
        while True:
            text = self.q.get()
            if text is None: break
            engine.say(text)
            engine.runAndWait()
            self.q.task_done()

    def speak(self, text):
        now = time.time()
        # Cooldown to prevent spamming the exact same message
        if text == self.last_msg and now - self.last_time < SPEECH_COOLDOWN:
            return

        self.last_msg = text
        self.last_time = now

        # Clear queue to drop stale messages and only speak the latest
        with self.q.mutex:
            self.q.queue.clear()

        self.q.put(text)
        print("[VOICE]", text)

# ==========================================
# CAMERA INIT (FIXED)
# ==========================================
def init_camera():
    print("[INFO] Connecting to mobile camera...")
    cap = cv2.VideoCapture(MOBILE_CAMERA_URL)

    time.sleep(2)

    if not cap.isOpened():
        print("[ERROR] Camera not opened")
        return None

    print("[INFO] Camera connected")
    return cap

# ==========================================
# MAIN
# ==========================================
def main():
    print("[INFO] Loading YOLO...")
    model = YOLO("yolov8n.pt")

    sensor = SensorReader(SERIAL_PORT, SERIAL_BAUD)
    voice = Voice()
    cap = init_camera()

    if cap is None:
        return

    frame_count = 0

    while True:
        ret, frame = cap.read()

        if not ret:
            print("[WARNING] Camera lost, reconnecting...")
            cap.release()
            time.sleep(2)
            cap = cv2.VideoCapture(MOBILE_CAMERA_URL)
            continue

        frame = cv2.resize(frame, (640,480))
        frame_count += 1

        if frame_count % 2 != 0:
            cv2.imshow("Blind Assist", frame)
            if cv2.waitKey(1)==27:
                break
            continue

        results = model(frame, verbose=False)

        width = frame.shape[1]
        third = width/3

        left = center = right = 0
        detected = []

        for r in results:
            for box in r.boxes:
                cls = int(box.cls[0])
                name = model.names[cls]

                if name in IGNORE_OBJECTS:
                    continue

                if name not in DANGER_OBJECTS and name not in INDOOR_OBSTACLES:
                    continue

                x1,y1,x2,y2 = map(int,box.xyxy[0])
                cx = (x1+x2)/2

                if cx < third:
                    pos = "left"; left+=1
                elif cx > 2*third:
                    pos = "right"; right+=1
                else:
                    pos = "ahead"; center+=1

                detected.append((name,pos,x1,y1,x2,y2))

        # Safe path logic
        if left==0 and center==0 and right==0:
            nav = "path clear"
        elif center>0:
            nav = "stop"
        elif left>0:
            nav = "move right"
        elif right>0:
            nav = "move left"
        else:
            nav = "stop"

        # Sensor fusion
        dist = sensor.get_distance()
        dist_cat = sensor.get_category()

        if detected:
            name,pos,_,_,_,_ = detected[0]
        else:
            name,pos = "", ""

        if dist_cat == "very close":
            msg = f"danger very close stop"
        elif dist_cat == "near":
            if name:
                msg = f"{name} {pos} {nav}"
            else:
                msg = f"obstacle near {nav}"
        else:
            msg = nav

        voice.speak(msg)

        # Draw boxes
        for name,pos,x1,y1,x2,y2 in detected:
            cv2.rectangle(frame,(x1,y1),(x2,y2),(0,0,255),2)
            cv2.putText(frame,name,(x1,y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,255,255),2)

        cv2.imshow("Blind Assist", frame)

        if cv2.waitKey(1)==27:
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()