import cv2
import torch
import time
import math
import json
from pathlib import Path
from itertools import permutations
from ultralytics import YOLO
from cart.cart_logic import ShoppingCart
from backend.checkout import checkout

PROJECT_DIR = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_DIR / "models/final_training/weights/best.pt"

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


with open(PROJECT_DIR / "roi_config.json", "r") as f:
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

STATE_PATH = Path(__file__).resolve().parent / "live_state.json"
last_publish = 0.0

REQUEST_PATH = STATE_PATH.parent / "checkout_request.json"
receipt = None
checkout_result = None

def read_checkout_request():
    try:
        request = json.loads(REQUEST_PATH.read_text())
        REQUEST_PATH.unlink()
        return request if isinstance(request, dict) else None
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return None

def publish_live_state(online=True, force=False):
    global last_publish

    now = time.monotonic()

    if not force and now - last_publish < 0.25:
        return

    state = {
        "online": online,
        "receipt": receipt,
        "checkout_result": checkout_result,
        "session_id": shopping_cart.session_id,
        "system_ready": system_ready,
        "checkout_completed": checkout_completed,
        "stabilizing": bool(candidate_counts),
        "items": dict(shopping_cart.items),
        "item_count": sum(shopping_cart.items.values()),
        "total": shopping_cart.calculate_total(),
        "pickups": event_counts["PICKUP"],
        "returns": event_counts["RETURN"],
        "updated_at": time.time()
    }

    temp_path = STATE_PATH.with_suffix(".tmp")
    temp_path.write_text(json.dumps(state, indent=4))
    temp_path.replace(STATE_PATH)

    last_publish = now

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

publish_live_state(online=False, force=True)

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

        publish_live_state()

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

        request = read_checkout_request()

        if key == ord("c") or request is not None:
            error_message = None

            if request is not None:
                checkout_result = {
                    "request_id": request.get("request_id"),
                    "success": False
                }

                if request.get("session_id") != shopping_cart.session_id:
                    error_message = "Shopping session changed."

                elif not isinstance(request.get("created_at"), (int, float)):
                    error_message = "Invalid checkout request."

                elif not 0 <= time.time() - request["created_at"] <= 10:
                    error_message = "Checkout request expired."

                elif request.get("items") != shopping_cart.items:
                    error_message = "Cart changed. Please try again."

            if error_message is None:
                if checkout_completed:
                    error_message = "Checkout already completed."

                elif not system_ready:
                    error_message = "System not ready."

                elif candidate_counts or shelf_counts != stable_counts:
                    error_message = "Wait for billing to stabilize."

                elif not shopping_cart.items:
                    error_message = "Cannot checkout an empty cart."

            if error_message is None:
                try:
                    bill_id, bill = checkout(shopping_cart)
                except Exception as error:
                    error_message = str(error)
                else:
                    checkout_completed = True

                    receipt = {
                        "bill_id": bill_id,
                        "session_id": shopping_cart.session_id,
                        "items": bill["items"],
                        "total": bill["total"],
                        "created_at": time.time()
                    }

                    if request is not None:
                        checkout_result["success"] = True

                    print("Checkout successful:", bill_id, flush=True)
                    print(f"Total: Rs. {bill['total']:.2f}", flush=True)
                    print("Transaction saved to database.", flush=True)
                    print("Inventory stock updated.", flush=True)
                    print("Restock shelf and press R.", flush=True)

            if error_message is not None:
                print("Checkout rejected:", error_message, flush=True)

                if request is not None:
                    checkout_result["message"] = error_message

            publish_live_state(force=True)

        if key == ord("r"):
            if shelf_counts != initial_counts:
                print("Restock all 8 products before reset.")
                continue

            checkout_completed = False
            receipt = None
            checkout_result = None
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
    publish_live_state(online=False, force=True)

print("Live tracking stopped.")
