import cv2
import math
import time
import pyttsx3
import threading
from ultralytics import YOLO
import socket

# ==========================================
# Configuration Section
# ==========================================
# *** MOBILE CAMERA SETUP ***
# 1. Install "IP Webcam" app on your Android phone
# 2. Open the app and note your phone's IP address (shown in the app)
# 3. Start the server in the app
# 4. Update MOBILE_CAMERA_IP below with your phone's IP
# 5. Keep your phone and PC on the same WiFi network

MOBILE_CAMERA_IP = "10.154.33.28"  # Replace with your phone's IP address
MOBILE_CAMERA_PORT = 8080
MOBILE_CAMERA_URL = f"http://{MOBILE_CAMERA_IP}:{MOBILE_CAMERA_PORT}/video"

# Fallback to built-in camera (0) if mobile camera is unavailable
USE_FALLBACK_CAMERA = True
FALLBACK_CAMERA_INDEX = 0

# Camera connection timeout
CAMERA_TIMEOUT = 5  # seconds

# Which camera to use: 'mobile', 'usb', or 'builtin'
CAMERA_MODE = 'mobile'  # Change to 'builtin' for built-in webcam

# Object Priority Configuration
HIGH_PRIORITY = ['person', 'car', 'bicycle', 'motorcycle', 'bus', 'truck']
MEDIUM_PRIORITY = ['chair', 'table', 'dog', 'cat', 'stop sign', 'fire hydrant']
# Any object not in High or Medium is considered Low priority and will be ignored.

# Frame dimensions
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# Speech Configuration
SPEECH_INTERVAL = 3.0  # Speak at most every 3 seconds

# ==========================================
# Text-to-Speech Engine Setup
# ==========================================
class TTSEngine:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 150)
        self.is_speaking = False
        self.last_spoken_time = 0
        self.last_message = ""
        self.lock = threading.Lock()
    
    def _speak(self, text):
        with self.lock:
            self.is_speaking = True
        self.engine.say(text)
        self.engine.runAndWait()
        with self.lock:
            self.is_speaking = False
            
    def speak(self, text, force=False):
        current_time = time.time()
        with self.lock:
            # Check if we should speak
            if self.is_speaking:
                return
            
            # Don't repeat messages continuously unless forced
            if not force and current_time - self.last_spoken_time < SPEECH_INTERVAL:
                return
            
            self.last_message = text
            self.last_spoken_time = current_time
            
        t = threading.Thread(target=self._speak, args=(text,))
        t.daemon = True
        t.start()

# ==========================================
# Helper Functions
# ==========================================
def check_mobile_camera_availability(ip, port, timeout=CAMERA_TIMEOUT):
    """Check if mobile camera is available by testing connectivity."""
    try:
        socket.settimeout(timeout)
        result = socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect_ex((ip, port))
        socket.settimeout(None)
        return result == 0
    except Exception as e:
        print(f"Connection check failed: {e}")
        return False

def init_camera():
    """Initialize camera based on configuration."""
    if CAMERA_MODE == 'mobile':
        print(f"Attempting to connect to mobile camera at {MOBILE_CAMERA_URL}...")
        
        # Check if mobile camera is reachable
        if not check_mobile_camera_availability(MOBILE_CAMERA_IP, MOBILE_CAMERA_PORT):
            print(f"⚠️  Mobile camera at {MOBILE_CAMERA_IP}:{MOBILE_CAMERA_PORT} is not reachable.")
            if not USE_FALLBACK_CAMERA:
                print("ERROR: Mobile camera unavailable and fallback is disabled.")
                return None
            print(f"Falling back to built-in camera (index {FALLBACK_CAMERA_INDEX})...")
            cap = cv2.VideoCapture(FALLBACK_CAMERA_INDEX)
        else:
            print("✓ Mobile camera found. Connecting...")
            cap = cv2.VideoCapture(MOBILE_CAMERA_URL)
    else:
        print(f"Using built-in camera (index {FALLBACK_CAMERA_INDEX})...")
        cap = cv2.VideoCapture(FALLBACK_CAMERA_INDEX)
    
    return cap

def get_position(x_center, frame_width):
    third = frame_width / 3
    if x_center < third:
        return "Left"
    elif x_center > 2 * third:
        return "Right"
    else:
        return "Center"

def get_distance(box_width, box_height, frame_width, frame_height):
    box_area = box_width * box_height
    frame_area = frame_width * frame_height
    ratio = box_area / frame_area
    
    if ratio > 0.4:
        return "Very close"
    elif ratio > 0.15:
        return "Near"
    else:
        return "Far"
        
def get_priority(class_name):
    if class_name in HIGH_PRIORITY:
        return 2
    elif class_name in MEDIUM_PRIORITY:
        return 1
    return 0

# ==========================================
# Main Application
# ==========================================
def main():
    print("=" * 50)
    print("BLIND ASSIST - Assistive Navigation System")
    print("=" * 50)
    print(f"Camera Mode: {CAMERA_MODE}")
    if CAMERA_MODE == 'mobile':
        print(f"Mobile Camera: {MOBILE_CAMERA_URL}")
    print("=" * 50)
    
    print("\nLoading YOLOv8s model (Small model for better accuracy)...")
    # Initialize YOLO model (ensure it uses CPU if no GPU available)
    model = YOLO("yolov8s.pt")  # Upgraded from yolov8n to yolov8s
    
    # Initialize Text-to-Speech
    tts = TTSEngine()
    tts.speak("System initialized. Starting navigation.", force=True)
    
    # Initialize Camera
    cap = init_camera()
    
    if cap is None or not cap.isOpened():
        print("ERROR: Could not connect to any camera.")
        tts.speak("Error. No camera available.", force=True)
        return

    frame_count = 0
    prev_time = time.time()
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Warning: Camera frame not received. Attempting to reconnect...")
                tts.speak("Camera feed lost. Reconnecting.", force=True)
                time.sleep(2)  # Wait before trying to reconnect
                cap = init_camera()
                if cap is None or not cap.isOpened():
                    print("ERROR: Could not reconnect to camera.")
                    break
                continue
                
            frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
            frame_count += 1
            
            # FPS Calculation
            current_time = time.time()
            fps = 1 / (current_time - prev_time) if (current_time - prev_time) > 0 else 0
            prev_time = current_time
            cv2.putText(frame, f"FPS: {int(fps)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Optimization: Run detection every 2 frames
            if frame_count % 2 != 0:
                cv2.imshow("Assistive Navigation View", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                continue
                
            # Perform Object Detection using YOLOv8
            results = model(frame, verbose=False)
            
            highest_priority_obj = None
            highest_priority_score = -1
            largest_area = 0
            
            # Process detections
            for r in results:
                boxes = r.boxes
                for box in boxes:
                    # Parse bounding box info
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    conf = float(box.conf[0])
                    cls_id = int(box.cls[0])
                    class_name = model.names[cls_id]
                    
                    priority = get_priority(class_name)
                    
                    # Ignore low priority objects
                    if priority == 0:
                        continue
                        
                    box_w = x2 - x1
                    box_h = y2 - y1
                    area = box_w * box_h
                    x_center = x1 + (box_w / 2)
                    
                    # Selection logic: highest priority class, then largest area (closest element)
                    if priority > highest_priority_score or (priority == highest_priority_score and area > largest_area):
                        highest_priority_score = priority
                        largest_area = area
                        
                        position = get_position(x_center, FRAME_WIDTH)
                        distance = get_distance(box_w, box_h, FRAME_WIDTH, FRAME_HEIGHT)
                        
                        highest_priority_obj = {
                            'class': class_name,
                            'position': position,
                            'distance': distance,
                            'conf': conf,
                            'box': (x1, y1, x2, y2),
                            'priority': priority
                        }
            
            # Display tracking boxes and generate voice feedback
            if highest_priority_obj:
                x1, y1, x2, y2 = highest_priority_obj['box']
                class_name = highest_priority_obj['class']
                conf = highest_priority_obj['conf']
                pos = highest_priority_obj['position']
                dist = highest_priority_obj['distance']
                priority = highest_priority_obj['priority']
                
                # Draw bounding box for the prioritized object
                color = (0, 0, 255) if priority == 2 else (0, 255, 255) # Red for high, Yellow for medium
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                
                label = f"{class_name} {conf:.2f} | {pos} | {dist}"
                cv2.putText(frame, label, (max(0, x1), max(20, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                
                # Navigation logic mapping
                if pos == "Left":
                    action = "move right"
                elif pos == "Right":
                    action = "move left"
                else: 
                    action = "stop"
                    
                msg = f"{action}"
                tts.speak(msg)
            else:
                tts.speak("path clear")
                
            # Show the frame
            cv2.imshow("Assistive Navigation View", frame)
            
            # Break on 'q' press
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except Exception as e:
        print(f"Application error: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("Application closed.")

if __name__ == "__main__":
    main()
