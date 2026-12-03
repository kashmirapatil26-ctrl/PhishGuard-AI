"""QR image handling. Images are only ever decoded as pixels in memory.

Nothing is written to disk, and the text found inside a QR code is never
opened, fetched or redirected to by the server.
"""
import struct

import cv2
import numpy as np

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _jpeg_size(data):
    """Read width/height from a JPEG's SOF marker without decoding the image."""
    i = 2
    n = len(data)
    while i + 9 < n:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if marker == 0xFF:
            i += 1
            continue
        seglen = struct.unpack(">H", data[i + 2:i + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        i += 2 + seglen
    return None


def check_image(data, max_bytes, max_pixels):
    """Validate an upload by its real content (not its file name).

    Returns an error message, or None when the file looks like a usable PNG/JPEG.
    """
    if not data:
        return "The uploaded file is empty."
    if len(data) > max_bytes:
        return f"That image is larger than {max_bytes // (1024 * 1024)} MB. Upload a smaller file."
    if data.startswith(PNG_SIG):
        if len(data) < 24:
            return "That PNG file looks damaged."
        w, h = struct.unpack(">II", data[16:24])
    elif data.startswith(b"\xff\xd8\xff"):
        size = _jpeg_size(data)
        if not size:
            return "That JPEG file looks damaged."
        w, h = size
    else:
        return "Unsupported or damaged file. Upload a real PNG, JPG or JPEG image."
    if w < 20 or h < 20:
        return "That image is too small to contain a readable QR code."
    if w * h > max_pixels:
        return "That image has too many pixels. Upload a smaller picture of the QR code."
    return None


def decode_qr(image_bytes):
    """Decode a QR code from raw image bytes. Returns the text, or None if none was found."""
    try:
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            return None

        # very large photos are slow to scan; shrink them first
        longest = max(img.shape[:2])
        if longest > 2000:
            scale = 2000 / longest
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

        detector = cv2.QRCodeDetector()
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # try the image as-is, then upscaled, then thresholded - photos of screens often need it
        attempts = [img, cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC),
                    cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]]
        for candidate in attempts:
            data, _, _ = detector.detectAndDecode(candidate)
            if data:
                return data
    except cv2.error:
        return None
    return None


def is_url(payload):
    low = payload.lower()
    return low.startswith(("http://", "https://", "www.")) or (
        " " not in payload and "." in payload and "/" in payload)
