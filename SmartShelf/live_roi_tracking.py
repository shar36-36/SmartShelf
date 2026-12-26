import cv2
import torch
import time
import math
import json
from itertools import permutations
from ultralytics import YOLO

MODEL_PATH = "models/final_training/weights/best.pt"

device = "mps" if torch.backends.mps.is_available() else "cpu"
model = YOLO(MODEL_PATH)

PRODUCT_IDS = {
    "diet_coke": [1, 2],
    "kitkat": [3, 4],
    "maggi": [5, 6],
    "oreo": [7, 8]
}

COLORS = {
    "diet_coke": (255, 150, 0),
    "kitkat": (0, 0, 255),
    "maggi": (0, 255, 255),
    "oreo": (255, 0, 150)
}


with open("roi_config.json", "r") as f:
    roi = json.load(f)

SHELF_ROI = roi["shelf_roi"]
CART_ROI = roi["cart_roi"]

def inside_roi(point, region):
    x, y = point
    x1, y1, x2, y2 = region
    return x1 <= x < x2 and y1 <= y < y2

def get_zone(center):
    if inside_roi(center, SHELF_ROI):
        return "SHELF"
    if inside_roi(center, CART_ROI):
        return "CART"
    return "MOVING"

def draw_roi(frame, region, label, color):
    x1, y1, x2, y2 = region

    cv2.rectangle(
        frame, (x1, y1), (x2, y2), color, 3
    )

    cv2.putText(
        frame, label,
        (x1 + 10, y1 + 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8, color, 2
    )


tracks = {}

def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    raise RuntimeError("Could not open webcam")

print("Model loaded successfully")
print("Device:", device)
print("Tracker: SmartShelf Custom Tracker")
print("Fixed IDs: 1-8")
print("Press Q to quit. Press R to reset IDs.")

try:
    while True:
        ret, frame = cap.read()

        if not ret:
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

        detections = {
            name: [] for name in PRODUCT_IDS
        }

        for box in results[0].boxes:
            cls = int(box.cls.item())
            name = model.names[cls]

            if name not in PRODUCT_IDS:
                continue

            x1, y1, x2, y2 = map(
                int, box.xyxy[0].tolist()
            )

            center = (
                (x1 + x2) // 2,
                (y1 + y2) // 2
            )

            detections[name].append({
                "box": (x1, y1, x2, y2),
                "center": center,
                "conf": float(box.conf.item())
            })

        height, width = frame.shape[:2]

        if (width, height) != (
            roi["frame_width"],
            roi["frame_height"]
        ):
            raise RuntimeError("Camera resolution changed")

        draw_roi(
            frame, SHELF_ROI,
            "SHELF ROI", (0, 255, 0)
        )

        draw_roi(
            frame, CART_ROI,
            "CART ENTRY ROI", (255, 0, 0)
        )

        visible_count = 0

        for name, ids in PRODUCT_IDS.items():

            items = sorted(
                detections[name],
                key=lambda d: d["conf"],
                reverse=True
            )[:2]

            if not items:
                continue

            items.sort(key=lambda d: d["center"][0])

            def matching_cost(order):
                cost = 0

                for item, track_id in zip(items, order):
                    if track_id in tracks:
                        cost += distance(
                            item["center"],
                            tracks[track_id]
                        )
                    else:
                        cost += 100

                return cost

            assignments = min(
                permutations(ids, len(items)),
                key=matching_cost
            )

            for item, track_id in zip(items, assignments):

                tracks[track_id] = item["center"]

                x1, y1, x2, y2 = item["box"]
                color = COLORS[name]

                zone = get_zone(item["center"])
                label = f"ID {track_id} | {name} | {zone}"

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    color,
                    2
                )

                cv2.putText(
                    frame,
                    label,
                    (x1, max(20, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color,
                    2
                )

                visible_count += 1

        fps = 1 / max(
            time.perf_counter() - start,
            0.000001
        )

        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (20, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Visible Products: {visible_count}/8",
            (20, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.imshow(
            "SmartShelf - ROI Tracking",
            frame
        )

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        if key == ord("r"):
            tracks.clear()
            print("SmartShelf IDs reset")

finally:
    cap.release()
    cv2.destroyAllWindows()

print("Live tracking stopped.")
