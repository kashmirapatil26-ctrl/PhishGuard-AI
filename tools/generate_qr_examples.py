"""Regenerates the sample QR images used by Try Example (static/images/qr_examples/).

Run from the project folder:  python tools/generate_qr_examples.py
Needs only opencv-python-headless, which the app already requires.
"""
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from analyzer.examples import QR_EXAMPLES  # noqa: E402

OUT = os.path.join(ROOT, "static", "images", "qr_examples")
os.makedirs(OUT, exist_ok=True)

for item in QR_EXAMPLES:
    encoder = cv2.QRCodeEncoder.create()
    code = encoder.encode(item["payload"])            # small module-per-pixel image
    code = cv2.resize(code, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    code = cv2.copyMakeBorder(code, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)  # quiet zone
    path = os.path.join(OUT, f"qr_{item['id']}.png")
    cv2.imwrite(path, code)
    check, _, _ = cv2.QRCodeDetector().detectAndDecode(cv2.imread(path))
    status = "ok" if check == item["payload"] else "DECODE MISMATCH"
    print(f"{item['id']:12} {status}")
