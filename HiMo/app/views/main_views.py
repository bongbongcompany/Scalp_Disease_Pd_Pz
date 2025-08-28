# app/views/main_views.py
from flask import Blueprint, render_template, request, jsonify, url_for, redirect, current_app
from ..data_util import (
    load_models,
    encode_img,
    encode_meta,
    predicts,
    load_places_data
)
from ..utils import auth_util, email_util
import os
import pandas as pd
import json
import csv
from flask import request, jsonify
from flask_login import login_required, current_user


# 'main'이라는 이름의 블루프린트 객체를 생성합니다.
bp = Blueprint('main', __name__, url_prefix='/')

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
                'url': row['링크'],
                'likes': int(row.get('likes', 0)),
                'recommended': False
            })

    # 찜 수가 하나도 없으면 → 처음 8개 추천
    if all(p['likes'] == 0 for p in products):
        for i in range(min(8, len(products))):
            products[i]['recommended'] = True
    else:
        # 찜 수 기준으로 상위 8개 추천
        sorted_by_likes = sorted(products, key=lambda p: p['likes'], reverse=True)
        for i in range(min(8, len(sorted_by_likes))):
            sorted_by_likes[i]['recommended'] = True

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
    places = load_places_data('seoul_places.csv')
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

# 찜하기 추가/제거 API
@bp.route('/favorite/', methods=['POST'])
@login_required
def favorite():
    data = request.get_json()
    product_name = data.get('product_name')
    user_id = current_user.id

    # DB 로직 예시 (auth_util 모듈 혹은 ORM을 쓰는 경우에 맞게 구현)
    # user_favorites = get_user_favorites(user_id)
    # if product_name in user_favorites:
    #     remove_favorite(user_id, product_name)
    #     status = 'removed'
    # else:
    #     add_favorite(user_id, product_name)
    #     status = 'added'

    # 임시 예시: 성공 응답
    return jsonify({'status': 'added'})  # 혹은 removed

# 장바구니 추가 API
@bp.route('/cart/', methods=['POST'])
@login_required
def add_to_cart():
    data = request.get_json()
    product_name = data.get('product_name')
    user_id = current_user.id

    # DB 로직 예시
    # add_to_cart(user_id, product_name)

    return jsonify({'status': 'success'})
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