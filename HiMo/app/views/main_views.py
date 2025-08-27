# app/views/main_views.py
from flask import Blueprint, render_template, request, jsonify, url_for, redirect, current_app
from ..data_util import (
    load_models,
    encode_img,
    encode_meta,
    predicts,
)
from ..utils import auth_util, email_util
import os
import pandas as pd
import json
import csv 

# 'main'이라는 이름의 블루프린트 객체를 생성합니다.
bp = Blueprint('main', __name__, url_prefix='/')

# --- CSV 데이터 로딩 로직 (오류 해결) ---
# 앱 시작 시에는 경로만 정의하고, 실제 파일은 필요할 때 읽습니다.
CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data_file', 'seoul_places.csv')
places_df = None

# CSV 파일 경로
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
csv_path = os.path.join(BASE_DIR, '..', 'data_file', 'seoul_places.csv')

# CSV 읽기
places_df = pd.read_csv(csv_path)
places_df = places_df.fillna('')  # 결측치 처리

def load_places_data():
    """CSV 파일을 필요할 때만 읽어오는 함수"""
    global places_df
    if places_df is None:
        try:
            places_df = pd.read_csv(CSV_PATH)
            places_df = places_df.fillna('')
            print(f"성공: {CSV_PATH} 에서 데이터를 불러왔습니다.")
        except FileNotFoundError:
            print(f"오류: {CSV_PATH} 에서 파일을 찾을 수 없습니다.")
            places_df = pd.DataFrame()
    return places_df

# --- 라우트 함수들 ---
def load_products():
    products = []
    csv_path = os.path.join(current_app.root_path, 'data', 'products.csv')
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            products.append({
                'name': row['제품명'],
                'problem': row['질환'],
                'ingredient': row['주요 성분'],
                'price': row['가격(대략)'],
                'url': row['링크']
            })
    return products

@bp.route('/')
def index():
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

@bp.route('/map/')
def care_map():
    df = load_places_data() # 필요할 때 데이터 로드
    places = df.to_dict(orient='records')
    return render_template('pages/map.html', places=places)

@bp.route('/api/places/')
def get_places():
    df = load_places_data() # 필요할 때 데이터 로드
    return jsonify(df.to_dict(orient='records'))

@bp.route('/model-intro/')
def model_intro():
    return render_template('pages/model_intro.html')

@bp.route('/shopping/')
def shopping():
    products = load_products()
    return render_template('pages/shopping.html', products=products)

# --- 인증 관련 라우트 ---

@bp.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # --- 여기에 실제 로그인 처리 로직(DB 확인 등) 추가 ---
        # user_id = request.form.get('user_id')
        # password = request.form.get('password')
        # ...
        
        # 로그인이 성공했다고 가정하고 메인 페이지로 이동
        return redirect(url_for('main.index'))
    
    # GET 요청 시 로그인 페이지 보여주기
    return render_template('pages/login.html')

@bp.route('/register/', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user_id = request.form['user_id']
        user_name = request.form['user_name']
        password = request.form['password']
        email = request.form['email']
        
        if auth_util.find_user_by_email(email):
            return "이미 가입된 이메일입니다."

        hashed_password = auth_util.hash_password(password)
        verification_code = email_util.generate_code()
        
        email_util.send_verification_email(email, verification_code)
        
        auth_util.insert_user(user_id, user_name, hashed_password, email, verification_code)
        
        # 인증 코드 입력 페이지로 이동
        return redirect(url_for('main.verify_email', email=email))
    
    # GET 요청 시 회원가입 페이지 보여주기
    return render_template('pages/register.html')

@bp.route('/verify/', methods=['GET', 'POST'])
def verify_email():
    if request.method == 'POST':
        email = request.form['email']
        code = request.form['code']
        user = auth_util.find_user_by_email(email)
        
        if user and user['verification_code'] == code:
            auth_util.set_user_verified(email)
            # 인증 성공 시 로그인 페이지로 이동
            return redirect(url_for('main.login'))
        else:
            return "인증 코드가 올바르지 않습니다."

    email = request.args.get('email')
    return render_template('auth/verify.html', email=email)

# --- 질환 정보 페이지 라우트 ---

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