# app/views/main_views.py
from flask import Blueprint, render_template, request, jsonify, url_for, redirect, current_app, session, flash
from ..data_util import (
    load_models,
    encode_img,
    encode_meta,
    predicts,
    load_places_data
)
import random
import string
from ..utils import auth_util, email_util
import os
import pandas as pd
import json
import csv
from flask import request, jsonify
from flask_login import login_required, current_user
from ..db_util import validate_form, create_user, get_user_info, check_password, update_user_password, delete_user ,get_all_products, get_favorite, get_cart
from ..email_util import send_email_code, verify_email_code, clear_email_code, send_temp_password_email

from PIL import Image, UnidentifiedImageError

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
    if request.method == "POST":
        file = request.files.get("image")

        if not file or file.filename == "":
            return render_template("pages/diagnosis.html", results=None, error="이미지를 업로드해주세요.", values=request.form)

        try:
            img = Image.open(file.stream)
            img.verify()
        except UnidentifiedImageError:
            return render_template("pages/diagnosis.html", results=None, error="유효하지 않은 이미지입니다.", values=request.form)

        models = load_models()
        x_img, preview_uri = encode_img(file)
        x_meta = encode_meta(request.form)
        results = predicts(models, x_img, x_meta)

        return render_template("pages/diagnosis.html", results=results, image_url=preview_uri, values=request.form)

    # GET 요청일 때도 values 넘겨줘야 템플릿에서 오류 안 남
    return render_template("pages/diagnosis.html", results=None, values={})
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

ITEMS_PER_PAGE = 12

@bp.route('/shopping/')
def shopping():
    page = request.args.get('page', 1, type=int)
    rows = get_all_products()

    products = []
    for idx, row in enumerate(rows):
        products.append({
            'name': row['product_name'],
            'problem': row['category'],
            'ingredient': row['main_ingredients'],
            'price': row['price'],
            'url': row['link'],
            'recommended': False,
            'likes': row.get('likes', 0)
        })

    total = len(products)
    total_pages = (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE

    start = (page - 1) * ITEMS_PER_PAGE
    end = start + ITEMS_PER_PAGE
    paginated = products[start:end]

    for i, product in enumerate(paginated):
        product['recommended'] = (start + i) < 8

    #  ITEMS_PER_PAGE도 함께 넘겨줍니다!
    return render_template(
        'pages/shopping.html',
        products=paginated,
        page=page,
        total_pages=total_pages,
        ITEMS_PER_PAGE=ITEMS_PER_PAGE,
        current_user=current_user
    )

# 찜하기 추가/제거 API
@bp.route('/favorite/', methods=['POST'])
@login_required
def favorite():
    data = request.get_json()
    product_name = data.get('product_name')
    user_id = session['user_id']

    product_id = get_product_id_by_name(product_name)
    if not product_id:
        return jsonify({'status': 'error', 'message': '상품 없음'})

    value = data.get('value', True)  # true면 찜하기, false면 제거
    set_favorite(user_id, product_id, value)
    return jsonify({'status': 'success'})

@bp.route('/cart/', methods=['POST'])
@login_required
def add_cart():
    data = request.get_json()
    product_name = data.get('product_name')
    user_id = session['user_id']

    product_id = get_product_id_by_name(product_name)
    if not product_id:
        return jsonify({'status': 'error', 'message': '상품 없음'})

    add_to_cart(user_id, product_id)
    return jsonify({'status': 'success'})


@bp.route('/Mypage/')
def Mypage():
    if 'user_id' not in session:
        return redirect(url_for('main.login'))
    user_info = get_user_info(session['user_id'])

    return render_template('pages/Mypage.html', user=user_info)

@bp.route('/change-password/', methods=['POST'])
def change_password():
    # 1. 로그인 상태인지 확인
    if 'user_id' not in session:
        return redirect(url_for('main.login'))

    # 2. 폼에서 데이터 가져오기
    form = request.form
    current_pwd = form.get('current_pwd')
    new_pwd = form.get('new_pwd')
    confirm_pwd = form.get('confirm_pwd')

    if new_pwd != confirm_pwd:
        flash('새 비밀번호가 일치하지 않습니다.', 'error')
        return redirect(url_for('main.Mypage'))

    user = get_user_info(session['user_id'])
    if not user or not check_password(current_pwd, user.get('user_pwd')):
        flash('현재 비밀번호가 올바르지 않습니다.', 'error')
        return redirect(url_for('main.Mypage'))

    update_user_password(session['user_id'], new_pwd)

    flash('비밀번호가 성공적으로 변경되었습니다.', 'success')
    return redirect(url_for('main.Mypage'))


# app/views/main_views.py

@bp.route('/delete-account/', methods=['POST'])
def delete_account():
    if 'user_id' not in session:
        return redirect(url_for('main.login'))

    password = request.form.get('password')
    user = get_user_info(session['user_id'])

    if not user or not check_password(password, user.get('password')):
        flash('비밀번호가 올바르지 않아 계정을 삭제할 수 없습니다.', 'error')
        return redirect(url_for('main.Mypage'))

    delete_user(session['user_id'])
    
    session.clear()
    flash('회원 탈퇴가 완료되었습니다. 이용해주셔서 감사합니다.', 'success')
    return redirect(url_for('main.index'))
# --- 인증 관련 라우트 ---

@bp.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        form = request.form
        errors = validate_form(form)
        if errors:
            return render_template('pages/login.html', errors=errors, values=form)

        user = get_user_info(request.form.get('user_id','').strip())
        if not user:
            errors={'user_id': '존재하지 않는 아이디입니다.'}
            return render_template('pages/login.html', errors=errors, values=form)

        if not check_password(request.form.get('user_pwd',''), user['user_pwd']):
            errors={'user_pwd': '비밀번호가 올바르지 않습니다.'}
            return render_template('pages/login.html', errors=errors, values=form)
        # 정보 저장 - 로그인 유지
        session['user_id'] = user['user_id']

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

@bp.route('/logout/', endpoint='logout', methods=['GET'])
def logout():
    session.pop('user_id', None)
    session.pop('user_name', None)
    return redirect(url_for('main.index'))

@bp.route('/find_pwd/', methods=['GET', 'POST'])
def find_pwd():
    if request.method == 'POST':
        user_id = request.form.get('user_id')
        email = request.form.get('email')
        user = get_user_info(user_id)

        if not user or user.get('email') != email:
            flash('입력하신 정보와 일치하는 사용자가 없습니다.', 'error')
            return redirect(url_for('main.find_pwd'))

        temp_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
        
        update_user_password(user_id, temp_password)
        print(f"임시 비밀번호 생성: {temp_password}")

        is_sent, message = send_temp_password_email(email, temp_password)

        if is_sent:
            flash('가입하신 이메일로 임시 비밀번호를 발송했습니다.', 'success')
            return redirect(url_for('main.login'))
        else:
            flash(message, 'error')
            return redirect(url_for('main.find_pwd'))
        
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