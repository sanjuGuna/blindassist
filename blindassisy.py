import cv2
from ultralytics import YOLO
import pyttsx3
import time

# -------------------------
# Initialize TTS
# -------------------------
engine = pyttsx3.init()
engine.setProperty('rate',150)

# -------------------------
# Load YOLO model
# -------------------------
model = YOLO("yolov8n.pt")

# -------------------------
# Mobile camera stream (fallback to built-in webcam if phone not available)
# -------------------------
# url = "http://YOUR_PHONE_IP:8080/video"  # Uncomment and update with your phone's IP
cap = cv2.VideoCapture(0)  # Use built-in webcam (camera index 0)

# -------------------------
# Object priority list
# -------------------------
priority_objects = {
    "person":3,
    "car":3,
    "bicycle":3,
    "motorbike":3,
    "chair":2,
    "table":2,
    "dog":2
}

# -------------------------
# Control speech frequency
# -------------------------
last_spoken = ""
last_time = 0

frame_count = 0

while True:

    ret, frame = cap.read()

    if not ret:
        print("Frame not received")
        continue

    frame = cv2.resize(frame,(640,480))

    frame_count += 1

    # Skip frames for speed
    if frame_count % 2 != 0:
        cv2.imshow("Blind Assist System",frame)
        if cv2.waitKey(1) == 27:
            break
        continue

    results = model(frame,conf=0.25)

    height,width = frame.shape[:2]

    navigation_command = "path clear"

    for r in results:
        for box in r.boxes:

            cls = int(box.cls[0])
            label = model.names[cls]

            priority = priority_objects.get(label,1)

            if priority < 2:
                continue

            x1,y1,x2,y2 = map(int,box.xyxy[0])

            cv2.rectangle(frame,(x1,y1),(x2,y2),(0,255,0),2)
            cv2.putText(frame,label,(x1,y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,255,0),2)

            center = (x1+x2)/2

            # -------------------------
            # Direction detection
            # -------------------------
            if center < width/3:
                position = "left"
                navigation_command = "move right"

            elif center < 2*width/3:
                position = "ahead"
                navigation_command = "stop"

            else:
                position = "right"
                navigation_command = "move left"

            # -------------------------
            # Distance estimation
            # -------------------------
            box_height = y2-y1

            if box_height > 300:
                distance = "very close"
            elif box_height > 180:
                distance = "near"
            else:
                distance = "far"

            message = f"{label} {position}"

            if distance != "far":

                final_message = f"{label} {position}. {navigation_command}"

                if final_message != last_spoken and time.time()-last_time > 3:

                    print("ALERT:",final_message)

                    engine.say(final_message)
                    engine.runAndWait()

                    last_spoken = final_message
                    last_time = time.time()

    # If nothing detected
    if navigation_command == "path clear":
        if time.time()-last_time > 5:
            engine.say("path clear")
            engine.runAndWait()
            last_time = time.time()

    cv2.imshow("Blind Assist System",frame)

    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()