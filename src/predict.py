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
        crop_classes = [c for c in CLASS_NAMES if c.startswith(matched_prefix + "___")]
        if crop_classes:
            scores = {}
            for target_class in crop_classes:
                disease_name = target_class.split("___")[1]
                total_p = 0.0
                for i, c in enumerate(CLASS_NAMES):
                    c_crop, c_dis = c.split("___")
                    if c == target_class:
                        total_p += probs[i]
                    elif c_dis == disease_name and disease_name != "healthy":
                        total_p += probs[i]
                scores[target_class] = total_p

            tot = sum(scores.values())
            norm_scores = {k: v / tot for k, v in scores.items()} if tot > 0 else scores
            best_class = max(norm_scores, key=norm_scores.get)
            best_conf = float(norm_scores[best_class])

            sorted_items = sorted(norm_scores.items(), key=lambda x: x[1], reverse=True)
            top_matches = [
                {"disease": c, "confidence": float(p)}
                for c, p in sorted_items[:min(3, len(sorted_items))]
            ]
            return best_class, best_conf, top_matches

    idx = int(np.argmax(probs))
    top_k_indices = np.argsort(probs)[::-1][:3]
    top_matches = [
        {"disease": CLASS_NAMES[k], "confidence": float(probs[k])}
        for k in top_k_indices
    ]
    return CLASS_NAMES[idx], float(probs[idx]), top_matches