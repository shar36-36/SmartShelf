import cv2
import torch
import time
import math
import json
from itertools import permutations
from ultralytics import YOLO
from cart.cart_logic import ShoppingCart
from backend.checkout import checkout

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



STABILITY_SECONDS = 1.5

shopping_cart = ShoppingCart()

initial_counts = {
    name: 2 for name in PRODUCT_IDS
}

stable_counts = initial_counts.copy()
candidate_counts = {}
candidate_since = {}

event_counts = {"PICKUP": 0, "RETURN": 0}

system_ready = False
ready_since = None
checkout_completed = False

def update_shelf_counts(shelf_counts):
    global system_ready, ready_since

    now = time.monotonic()

    if not system_ready:
        if shelf_counts == initial_counts:
            if ready_since is None:
                ready_since = now

            if now - ready_since >= STABILITY_SECONDS:
                system_ready = True
                print("All 8 products confirmed. Billing ready!",
                      flush=True)
        else:
            ready_since = None

        return

    for name in PRODUCT_IDS:
        observed = shelf_counts[name]

        if observed == stable_counts[name]:
            candidate_counts.pop(name, None)
            candidate_since.pop(name, None)
            continue

        if candidate_counts.get(name) != observed:
            candidate_counts[name] = observed
            candidate_since[name] = now
            continue

        required_seconds = (
            3.0 if name == "diet_coke"
            else STABILITY_SECONDS
        )

        if now - candidate_since[name] < required_seconds:
            continue

        difference = stable_counts[name] - observed

        if difference > 0:
            for _ in range(difference):
                shopping_cart.handle_product_event(name, "pickup")
                event_counts["PICKUP"] += 1
                print(f"PICKUP | {name}", flush=True)

        elif difference < 0:
            for _ in range(-difference):
                shopping_cart.handle_product_event(name, "return")
                event_counts["RETURN"] += 1
                print(f"RETURN | {name}", flush=True)

        stable_counts[name] = observed

        candidate_counts.pop(name, None)
        candidate_since.pop(name, None)

        print("Virtual Cart:", shopping_cart.items, flush=True)
        print(f"Bill Total: Rs. {shopping_cart.calculate_total():.2f}",
              flush=True)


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
print("C: Checkout | R: New session | Q: Quit")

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
        shelf_counts = {name: 0 for name in PRODUCT_IDS}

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
                if zone == "SHELF":
                    shelf_counts[name] += 1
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

        if not checkout_completed:
            update_shelf_counts(shelf_counts)

        cv2.putText(
            frame,
            f"Cart Items: {sum(shopping_cart.items.values())}",
            (20, 90),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"Pickups: {event_counts['PICKUP']}",
            (20, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Returns: {event_counts['RETURN']}",
            (20, 150),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"Bill: Rs. {shopping_cart.calculate_total():.2f}",
            (20, 180),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

        status = (
            "CHECKOUT COMPLETE" if checkout_completed
            else "BILLING ACTIVE" if system_ready
            else "WAITING FOR FULL SHELF"
        )

        cv2.putText(
            frame, status, (20, 210),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7, (0, 255, 255), 2
        )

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
            "SmartShelf - Checkout",
            frame
        )

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        if key == ord("c"):
            if checkout_completed:
                print("Checkout already completed.", flush=True)

            elif not system_ready:
                print("System not ready.", flush=True)

            elif candidate_counts or shelf_counts != stable_counts:
                print("Wait for billing to stabilize.", flush=True)

            elif not shopping_cart.items:
                print("Cannot checkout an empty cart.", flush=True)

            else:
                try:
                    bill_id, bill = checkout(shopping_cart)
                except Exception as error:
                    print("Checkout failed:", error, flush=True)
                else:
                    checkout_completed = True

                    print("\n" + "=" * 40)
                    print("SMARTSHELF - FINAL BILL")
                    print("Bill ID:", bill_id)
                    print("=" * 40)

                    for item in bill["items"]:
                        print(
                            f"{item['product_name']} x "
                            f"{item['quantity']} = "
                            f"Rs. {item['subtotal']:.2f}"
                        )

                    print("-" * 40)
                    print(f"Total: Rs. {bill['total']:.2f}")
                    print("Checkout successful!")
                    print("Transaction saved to database.")
                    print("Inventory stock updated.")
                    print("Restock shelf and press R.")
                    print("=" * 40, flush=True)

        if key == ord("r"):
            if shelf_counts != initial_counts:
                print("Restock all 8 products before reset.")
                continue

            checkout_completed = False
            tracks.clear()
            stable_counts = initial_counts.copy()
            candidate_counts.clear()
            candidate_since.clear()
            system_ready = False
            ready_since = None
            shopping_cart.start_new_session()
            event_counts["PICKUP"] = 0
            event_counts["RETURN"] = 0
            print("SmartShelf IDs reset")

finally:
    cap.release()
    cv2.destroyAllWindows()

print("Live tracking stopped.")
