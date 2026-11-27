import json
from typing import List, Optional, Tuple
import numpy as np
from PIL import Image


try:
    from ai_edge_litert.interpreter import Interpreter
except ImportError:
    from tensorflow.lite import Interpreter

MODEL_PATH = "model/disease_model.tflite"
CLASSES_PATH = "model/class_names.json"

CLASS_NAMES = json.load(open(CLASSES_PATH))

CROP_OPTIONS = [
    {"id": "apple", "name": "Apple", "prefix": "Apple"},
    {"id": "blueberry", "name": "Blueberry", "prefix": "Blueberry"},
    {"id": "cherry", "name": "Cherry", "prefix": "Cherry_(including_sour)"},
    {"id": "corn", "name": "Corn (Maize)", "prefix": "Corn_(maize)"},
    {"id": "grape", "name": "Grape", "prefix": "Grape"},
    {"id": "orange", "name": "Orange (Citrus)", "prefix": "Orange"},
    {"id": "peach", "name": "Peach", "prefix": "Peach"},
    {"id": "pepper", "name": "Pepper (Bell)", "prefix": "Pepper,_bell"},
    {"id": "potato", "name": "Potato", "prefix": "Potato"},
    {"id": "raspberry", "name": "Raspberry", "prefix": "Raspberry"},
    {"id": "soybean", "name": "Soybean", "prefix": "Soybean"},
    {"id": "squash", "name": "Squash", "prefix": "Squash"},
    {"id": "strawberry", "name": "Strawberry", "prefix": "Strawberry"},
    {"id": "tomato", "name": "Tomato", "prefix": "Tomato"},
]

interpreter = Interpreter(model_path=MODEL_PATH)
interpreter.allocate_tensors()
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()


def predict(image: Image.Image, crop: Optional[str] = None) -> Tuple[str, float, List[dict]]:
    img = image.convert("RGB").resize((224, 224))
    # raw 0-255 pixel values: the model rescales internally, so do NOT divide by 255
    arr = np.expand_dims(np.array(img, dtype=np.float32), axis=0)

    interpreter.set_tensor(input_details[0]["index"], arr)
    interpreter.invoke()
    probs = interpreter.get_tensor(output_details[0]["index"])[0]

    matched_prefix = None
    if crop:
        c_clean = crop.strip().lower()
        if c_clean not in ("", "all", "auto", "any", "none"):
            for opt in CROP_OPTIONS:
                if c_clean in (opt["id"].lower(), opt["name"].lower(), opt["prefix"].lower()):
                    matched_prefix = opt["prefix"]
                    break

    if matched_prefix:
        indices = [i for i, name in enumerate(CLASS_NAMES) if name.startswith(matched_prefix + "___")]
        if indices:
            sub_probs = np.array([probs[i] for i in indices], dtype=np.float32)
            total = float(np.sum(sub_probs))
            norm_probs = sub_probs / total if total > 0 else sub_probs
            best_sub_idx = int(np.argmax(norm_probs))
            best_idx = indices[best_sub_idx]
            best_conf = float(norm_probs[best_sub_idx])

            top_k_sub = np.argsort(norm_probs)[::-1][:min(3, len(indices))]
            top_matches = [
                {"disease": CLASS_NAMES[indices[k]], "confidence": float(norm_probs[k])}
                for k in top_k_sub
            ]
            return CLASS_NAMES[best_idx], best_conf, top_matches

    idx = int(np.argmax(probs))
    top_k_indices = np.argsort(probs)[::-1][:3]
    top_matches = [
        {"disease": CLASS_NAMES[k], "confidence": float(probs[k])}
        for k in top_k_indices
    ]
    return CLASS_NAMES[idx], float(probs[idx]), top_matches