import base64, io, os, glob, threading
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.efficientnet import preprocess_input
from functools import lru_cache

# ====== 설정 ======
IMG_SIZE = (244, 244)
AGE_MAX = 90.0
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "static", "models")
MAP_PATH = os.path.join(BASE_DIR, "static", "map")

_predict_lock = threading.Lock()

@lru_cache(maxsize=1) 
def load_models():
    model_files = glob.glob(os.path.join(MODEL_PATH, "*.keras"))
    models = {}
    print(f"모델 파일 갯수: {len(model_files)}")
    for path in model_files:
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            m = load_model(path, compile=False)
            print(f"{name}: 로드 성공")
            models[name] = m
        except Exception as e:
            print(f"{name}: 로드 실패")
    return models

def encode_img(file_storage):
    raw = file_storage.read()
    data_uri = f"data:{file_storage.mimetype or 'image/jpeg'};base64,{base64.b64encode(raw).decode()}"

    img = Image.open(io.BytesIO(raw)).convert("RGB").resize(IMG_SIZE, Image.BILINEAR)
    arr = np.asarray(img, dtype="float32")            # 0~255
    arr = preprocess_input(arr)                       # EfficientNet 전처리(-1~1 등)
    x = arr[None, ...]                                # (1, 244, 244, 3)
    return x, data_uri

def encode_meta(form):
    gender = 1.0 if form.get("gender", "male") in ("male", "남") else 0.0
    age = float(form.get("age_band", "age20").replace("age", "")) / AGE_MAX
    q1 = {"s_1_2": 0.0, "s_1_1": 0.5, "s_2_1": 1.0}.get(form.get("shampoo_freq"), 0.5)
    scale_map = {"0": 0.0, "1_3": 0.33, "4_6": 0.66, "7": 1.0}
    q2 = scale_map.get(form.get("perm_cycle", "p_0").split("_", 1)[1], 0.0)
    q3 = scale_map.get(form.get("dye_cycle",  "d_0").split("_", 1)[1], 0.0)
    return np.array([[gender, age, q1, q2, q3]], dtype="float32")

def predicts(models, img, meta):
    preds = []
    with _predict_lock:
        for name, model in models.items():
            p = model.predict((img, meta), verbose=0)
            preds.append({"name": name, "prob": float(p[0, 0])})
    return preds

def load_places_data(name):
    csv_path = os.path.join(MAP_PATH, name)
    df = pd.read_csv(csv_path)
    return df.to_dict(orient='records')