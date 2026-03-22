import cv2
from ultralytics import YOLO
import socket

# ==========================================
# Mobile Camera Configuration
# ==========================================
# Install "IP Webcam" app on your Android phone and start the server
# Update your phone's IP address below

MOBILE_CAMERA_IP = "100.74.225.166"  # Replace with your phone's IP
MOBILE_CAMERA_PORT = 8080
MOBILE_CAMERA_URL = f"http://{MOBILE_CAMERA_IP}:{MOBILE_CAMERA_PORT}/video"

# Use mobile camera (True) or built-in camera (False)
USE_MOBILE_CAMERA = True
CAMERA_TIMEOUT = 5

def check_mobile_camera():
    """Check if mobile camera is reachable."""
    try:
        socket.settimeout(CAMERA_TIMEOUT)
        result = socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect_ex((MOBILE_CAMERA_IP, MOBILE_CAMERA_PORT))
        socket.settimeout(None)
        return result == 0
    except:
        return False

# Load YOLO model
print("Loading YOLO model...")
model = YOLO("yolov8n.pt")
print("✓ Model loaded")

# Connect to camera with fallback
if USE_MOBILE_CAMERA and check_mobile_camera():
    print(f"✓ Connecting to mobile camera: {MOBILE_CAMERA_URL}")
    cap = cv2.VideoCapture(MOBILE_CAMERA_URL)
else:
    print("⚠️  Using built-in camera (fallback)")
    cap = cv2.VideoCapture(0)

print("Starting detection... (Press ESC to quit)")
while True:
    ret, frame = cap.read()
    
    if not ret:
        print("Frame not received. Reconnecting...")
        if USE_MOBILE_CAMERA and check_mobile_camera():
            cap = cv2.VideoCapture(MOBILE_CAMERA_URL)
        else:
            cap = cv2.VideoCapture(0)
        continue

    results = model(frame)

    annotated = results[0].plot()

    cv2.imshow("Blind Assist", annotated)

    if cv2.waitKey(1) == 27:  # ESC to exit
        break

cap.release()
cv2.destroyAllWindows()
print("Detection stopped.")