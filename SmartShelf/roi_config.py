import cv2
import json

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    raise RuntimeError("Could not open webcam")

for _ in range(20):
    ret, frame = cap.read()

cap.release()

if not ret:
    raise RuntimeError("Could not capture frame")

height, width = frame.shape[:2]
preview = cv2.resize(frame, (960, 540))

print("Select the entire shelf and press ENTER")
shelf = cv2.selectROI("Shelf ROI", preview, True, False)
cv2.destroyAllWindows()

print("Select the cart entrance and press ENTER")
cart = cv2.selectROI("Cart ROI", preview, True, False)
cv2.destroyAllWindows()

if shelf[2] == 0 or shelf[3] == 0:
    raise RuntimeError("Shelf selection cancelled")

if cart[2] == 0 or cart[3] == 0:
    raise RuntimeError("Cart selection cancelled")

def scale_roi(roi):
    x, y, w, h = roi
    return [
        round(x * width / 960),
        round(y * height / 540),
        round((x + w) * width / 960),
        round((y + h) * height / 540)
    ]

config = {
    "frame_width": width,
    "frame_height": height,
    "shelf_roi": scale_roi(shelf),
    "cart_roi": scale_roi(cart)
}

with open("roi_config.json", "w") as f:
    json.dump(config, f, indent=4)

print("ROI calibration successful!")
print(json.dumps(config, indent=4))
