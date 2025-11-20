# utils.py
import base64
import io
from PIL import Image
import os

def base64_to_pil(data_url):
    header, encoded = data_url.split(",", 1)
    data = base64.b64decode(encoded)
    return Image.open(io.BytesIO(data)).convert("RGB")

def ensure_dirs():
    dirs = [
        "data/encodings", "data/dataset",
        "data"
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)