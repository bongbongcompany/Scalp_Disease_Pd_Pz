# app/views/main_views.py

from flask import Blueprint, render_template, request
from ..data_util import (
    image_to_tensor_and_preview,
    encode_meta,
    load_models_all,
    predicts,
)

# 'main'이라는 이름의 블루프린트 객체를 생성합니다.
bp = Blueprint('main', __name__, url_prefix='/')

# --- 최상위 페이지 ---
@bp.route('/')
def index():
    # templates/index.html 파일을 보여줍니다.
    return render_template('index.html')

# --- pages 폴더 내의 페이지들 ---
@bp.route('/chatbot/')
def chatbot():
    return render_template('pages/chatbot.html')

@bp.route("/diagnosis/", methods=["GET", "POST"])
def diagnosis():
    print("\n\n\n")
    print(request.method)
    if request.method == "POST":
        f = request.files.get("image")
        x_img, preview_uri = image_to_tensor_and_preview(f)
        models = load_models_all()
        x_meta = encode_meta(request.form)
        results = predicts(models, x_img, x_meta)
        print("\n\n\n")
        return render_template("pages/diagnosis.html", results=results, image_url=preview_uri)
    print("\n\n\n")
    return render_template("pages/diagnosis.html", results=None)

@bp.route('/map/')
def care_map():
    return render_template('pages/map.html')

@bp.route('/model-intro/')
def model_intro():
    return render_template('pages/model_intro.html')

@bp.route('/shopping/')
def shopping():
    return render_template('pages/shopping.html')

@bp.route('/login/')
def login():
    return render_template('pages/login.html')


# --- pages/diseases 폴더 ---
@bp.route('/disease/baldness/')
def baldness():
    return render_template('pages/diseases/baldness.html')

@bp.route('/disease/dandruff/')
def disease_dandruff():
    return render_template('pages/diseases/dandruff.html')

@bp.route('/disease/erythema/')
def disease_erythema():
    return render_template('pages/diseases/erythema.html')

@bp.route('/disease/pustules/')
def disease_pustules():
    return render_template('pages/diseases/pustules.html')

@bp.route('/disease/scaling/')
def disease_scaling():
    return render_template('pages/diseases/scaling.html')

@bp.route('/disease/sebum/')
def disease_sebum():
    return render_template('pages/diseases/sebum.html')