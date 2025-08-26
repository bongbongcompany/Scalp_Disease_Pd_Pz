# app/views/main_views.py
from flask import Blueprint, render_template, request, jsonify, url_for, redirect
from ..data_util import (
    load_models,
    encode_img,
    encode_meta,
    predicts,
)
import os
import pandas as pd
import json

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
    models = load_models()
    if request.method == "POST":
        x_img, preview_uri = encode_img(request.files.get("image"))
        x_meta = encode_meta(request.form)
        results = predicts(models, x_img, x_meta)
        return render_template("pages/diagnosis.html", results=results, image_url=preview_uri)

    return render_template("pages/diagnosis.html", results=None)

# CSV 파일 경로
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
csv_path = os.path.join(BASE_DIR, '..','data_file', 'seoul_places.csv')

# CSV 읽기
places_df = pd.read_csv(csv_path)
places_df = places_df.fillna('')  # 결측치 처리

# --------------------------
# 지도 페이지
@bp.route('/map/')
def care_map():
    places = places_df.to_dict(orient='records')
    return render_template('pages/map.html', places=places)

# --------------------------
# API 제공
@bp.route('/api/places/')
def get_places():
    return jsonify(places_df.to_dict(orient='records'))

@bp.route('/model-intro/')
def model_intro():
    return render_template('pages/model_intro.html')

@bp.route('/shopping/')
def shopping():
    return render_template('pages/shopping.html')

@bp.route('/login/')
def login():
    return render_template('pages/login.html')

@bp.route('/signin/', methods=['GET', 'POST']) # methods=['GET', 'POST'] 추가
def signin():
    if request.method == 'POST':
        # --- 여기에 회원가입 처리 로직을 추가합니다 ---
        # 예: email = request.form.get('email')
        #     password = request.form.get('password')
        #     ... (데이터베이스에 회원 정보 저장) ...
        
        # 회원가입이 성공하면 메인 페이지로 이동시킵니다.
        return redirect(url_for('main.index'))
    
    # GET 요청일 때는 회원가입 폼 페이지만 보여줍니다.
    return render_template('pages/signin.html')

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