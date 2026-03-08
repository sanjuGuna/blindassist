import cv2
from ultralytics import YOLO

model = YOLO("yolov8n.pt")

cap = cv2.VideoCapture("http://100.74.225.166:8080/video")

while True:
    ret, frame = cap.read()

    results = model(frame)

    annotated = results[0].plot()

    cv2.imshow("Blind Assist", annotated)

    if cv2.waitKey(1) == 27:
        break