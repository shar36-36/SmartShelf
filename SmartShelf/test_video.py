from ultralytics import YOLO
from pathlib import Path
import torch

MODEL_PATH = "models/final_training/weights/best.pt"
VIDEO_PATH = "dataset/test_videos/macbook_normal.mp4"

assert Path(MODEL_PATH).is_file(), "Model not found"
assert Path(VIDEO_PATH).is_file(), "Video not found"

device = "mps" if torch.backends.mps.is_available() else "cpu"

model = YOLO(MODEL_PATH)

print("Model loaded successfully")
print("Classes:", model.names)
print("Device:", device)

model.predict(
    source=VIDEO_PATH,
    imgsz=640,
    conf=0.40,
    iou=0.50,
    device=device,
    save=True,
    show=False,
    project="outputs",
    name="video_test",
    exist_ok=False,
    verbose=False
)

print("Video testing completed!")
