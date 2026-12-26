# 🛒 SmartShelf

**Just shop. We'll do the math.**

## ✨ Project Overview

SmartShelf is an AI-powered automated retail billing,
inventory management and market basket analysis system.

The prototype uses a single webcam and a custom-trained
YOLOv8n model to recognize products and automatically
update a virtual shopping cart.

## 🛠️ Technologies Used

- Python 3.11
- YOLOv8n and Ultralytics
- OpenCV and PyTorch
- SQLite
- FastAPI and Uvicorn
- HTML, CSS and JavaScript
- Pandas and mlxtend
- Apriori algorithm

## 📂 Folder Structure

SmartShelf/
    Computer vision, backend, billing, database,
    trained models and unit tests.

SmartShelf_frontend_test/
    Customer website, admin dashboard, web server
    and market basket analysis.

Training/
    Final Google Colab training notebook.


## Installation

Install Python 3.11 and Git.

Clone the repository:

```bash
git clone https://github.com/shar36-36/SmartShelf.git ~/SmartShelf-repo
cd ~/SmartShelf-repo
```

The training dataset is not required for live inference.

Keep both application folders together inside the cloned repository.

The following commands are intended for macOS.

### AI and Backend Setup

```bash
cd ~/SmartShelf-repo/SmartShelf
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Web Application Setup

```bash
cd ~/SmartShelf-repo/SmartShelf_frontend_test
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 🚀 Running SmartShelf

### Terminal 1 - AI System

```bash
cd ~/SmartShelf-repo/SmartShelf
source .venv/bin/activate
python live_web.py
```

### Terminal 2 - Web Server

```bash
cd ~/SmartShelf-repo/SmartShelf_frontend_test
source .venv/bin/activate
python -m uvicorn web.server:app --host 0.0.0.0 --port 8000
```

## Physical Prototype Setup

Arrange two units of each product on the shelf:

- Diet Coke - Rs. 50
- KitKat - Rs. 30
- Maggi - Rs. 15
- Oreo - Rs. 10

Keep the webcam fixed and ensure adequate lighting.

For a different camera position or resolution,
reconfigure the regions of interest using:

```bash
python roi_config.py
```

Start live_web.py after calibration.

Wait until all eight products are detected and
the system indicates that billing is ready.

## Shopping and Checkout

Remove products from the shelf and place them
in the physical cart.

Wait for the shelf count to stabilize.

The virtual cart and bill update automatically.

Returning products to the shelf removes them
from the virtual cart.

Complete checkout through the customer website.

The transaction is recorded in SQLite, inventory
is updated and a digital receipt is generated.

Restock all eight products and press R in the
computer vision window to begin a new session.

Press Q to stop the AI application.

## Testing

```bash
cd ~/SmartShelf-repo/SmartShelf
source .venv/bin/activate
python -m unittest discover -s tests -v
```

## 📊 Model Evaluation

Final dataset: 372 images
Training images: 346
Validation images: 26

Precision: 96.3%
Recall: 89.7%
mAP@50: 96.0%
mAP@50-95: 76.3%

These are object detection validation metrics,
not end-to-end billing accuracy measurements.

## Project Scope and Limitations

SmartShelf is a controlled academic proof of concept.

It supports four product categories and one active
shopping session shared across connected devices.

Sustained occlusion or incorrect product detection
may affect shelf-count-based billing.

The included database contains demonstration
transactions, not commercial customer records.

Market basket analysis demonstrates association
rule mining on the available demonstration data.

Dependency installation and camera calibration
may require adjustments on another computer.

The original implementation was tested on macOS.
Windows and Linux installations have not been verified.


## Repository Notes

- Trained model weights are included.
- The original training dataset is kept private.
- The independent test video is excluded from GitHub.
- Virtual environments and runtime files are excluded.
- Intended for trusted local-network demonstrations.

## 👩‍💻 Team Members

Developed by students of the Department of Computer Science and Data Science, RNS Institute of Technology.

| Team Member | GitHub |
|---|---|
| Srisharada K | [@shar36-36](https://github.com/shar36-36) |
| Saidhanya V | [@Dhanya006](https://github.com/Dhanya006) |
| Rakshitha P | [@rakshithaprasanna10-maker](https://github.com/rakshithaprasanna10-maker) |
| Sahana P | [@sahanap24csds-crypto](https://github.com/sahanap24csds-crypto) |

*Built with teamwork, curiosity and a little bit of magic. ✨*

