import cv2
import torch
import time
from ultralytics import YOLO

MODEL_PATH = "models/final_training/weights/best.pt"

device = "mps" if torch.backends.mps.is_available() else "cpu"

model = YOLO(MODEL_PATH)

print("Model loaded successfully")
print("Classes:", model.names)
print("Device:", device)

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    raise RuntimeError("Could not open webcam")

print("Webcam started. Press Q to quit.")

try:
    while True:
        ret, frame = cap.read()

        if not ret:
            print("Could not read frame")
            break

        start = time.perf_counter()

        results = model.predict(
            source=frame,
            imgsz=640,
            conf=0.40,
            iou=0.50,
            device=device,
            verbose=False
        )

        annotated_frame = results[0].plot()

        fps = 1 / max(time.perf_counter() - start, 0.000001)

        cv2.putText(
            annotated_frame,
            f"FPS: {fps:.1f}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        cv2.imshow("SmartShelf - Live Detection", annotated_frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    cap.release()
    cv2.destroyAllWindows()

print("Live detection stopped.")
