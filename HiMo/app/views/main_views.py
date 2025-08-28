# app/views/main_views.py
from flask import Blueprint, render_template, request, jsonify, url_for, redirect, current_app, session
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
<<<<<<< HEAD
from ..db_util import validate_form, create_user, get_user_info, check_password
from ..email_util import send_email_code, verify_email_code, clear_email_code

=======

from ..db_util import validate_form, create_user, get_user_info, check_password
from ..email_util import send_email_code, verify_email_code, clear_email_code
>>>>>>> 305b92804c1b0d98ab12a6a3899ea6bd603ab1b6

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

@bp.route('/Mypage/')
def Mypage():
    return render_template('pages/Mypage.html')

# --- 인증 관련 라우트 ---

@bp.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        form = request.form
        errors = validate_form(form) # user_id / user_pwd를 검사
        if errors:
            return render_template('pages/login.html', errors=errors, values=form)

        user = get_user_info(request.form.get('user_id','').strip())
        if not user:
            errors={'user_id': '존재하지 않는 아이디입니다.'}
            return render_template('pages/login.html', errors=errors, values=form)

        if not check_password(request.form.get('user_pwd',''), user['password']):
            errors={'user_pwd': '비밀번호가 올바르지 않습니다.'}
            return render_template('pages/login.html', errors=errors, values=form)

        return redirect(url_for('main.index'))

    return render_template('pages/login.html', errors={}, values={})

@bp.route('/signup/', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        form = request.form

        if form.get('action') == 'send_code':
            print("이메일 인증코드 발송 요청")
            email = (form.get('user_email') or '').strip()
            email_errors = validate_form({'user_email': email})  # ✅ dict 확실히
            print(email_errors)
            if email_errors:
                return render_template('pages/signup.html',
                                        errors=email_errors,
                                        values=form,
                                        is_email_verified=False)
            ok, msg = send_email_code(form.get('user_email'))
            print(f"이메일 인증 전송({ok}): " + msg)
            if not ok:
                return render_template('pages/signup.html',
                                        errors={'user_email': msg},
                                        values=form,
                                        is_email_verified=False)
            return render_template('pages/signup.html',
                                    errors={},
                                    values=form,
                                    is_email_verified=False)
        if form.get('action') == 'signup':
            print("회원가입 요청")
            errors = validate_form(form)

            # 실제 세션과의 대조 → 인증 성공 여부 bool
            ok, msg = verify_email_code(form.get('user_email'), form.get('email_code'))
            print(f"이메일 인증 전송({ok}): " + msg)
            if not ok:
                errors['email_code'] = msg

            if errors:
                return render_template('pages/signup.html',
                                    errors=errors,
                                    values=form,
                                    is_email_verified=ok)

            # DB 생성
            if not create_user(form.get('user_id'), form.get('user_pwd'), form.get('user_email')):
                return render_template('pages/signup.html',
                                    errors={'user_id': '이미 사용 중인 아이디입니다.'},
                                    values=form,
                                    is_email_verified=ok)

            clear_email_code()
            return redirect(url_for('main.login'))

    return render_template('pages/signup.html', errors={}, values={}, is_email_verified=False)

@bp.route('/logout/')
def logout():
    # 세션에서 사용자 정보 삭제
    session.pop('user_id', None)
    session.pop('user_name', None)
    return redirect(url_for('main.index'))

# @bp.route('/verify/', methods=['GET', 'POST'])
# def verify_email():
#     if request.method == 'POST':
#         email = request.form['email']
#         code = request.form['code']
#         user = auth_util.find_user_by_email(email)
        
#         if user and user['verification_code'] == code:
#             auth_util.set_user_verified(email)
#             # 인증 성공 시 로그인 페이지로 이동
#             return redirect(url_for('main.login'))
#         else:
#             return "인증 코드가 올바르지 않습니다."

#     email = request.args.get('email')
#     return render_template('auth/verify.html', email=email)

@bp.route('/find_ID/')
def find_ID():
    return render_template('pages/login_in/find_ID.html')

@bp.route('/find_pwd/')
def find_pwd():  # <-- 함수 이름을 find_pwd로 정확하게 수정
    return render_template('pages/login_in/find_pwd.html')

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