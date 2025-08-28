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
import csv
from ..db_util import validate_form, create_user, get_user_info, check_password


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

# --- 인증 관련 라우트 ---

@bp.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''
        errors = validate_form({'user_id': username, 'user_pwd': password})

        # DB 인증 로직
        if errors:
            return render_template('pages/login.html',
                                   errors=errors,
                                   values={'username': username})
        user = get_user_info(username)
        if not user or not check_password(password, user['password']):
            errors['user_pwd'] = '아이디 또는 비밀번호가 올바르지 않습니다.'
            return render_template('pages/login.html',
                                   errors=errors,
                                   values={'username': username})

        return redirect(url_for('main.index'))

    return render_template('pages/login.html', errors={}, values={})

@bp.route('/logout/')
def logout():
    # 세션에서 사용자 정보 삭제
    session.pop('user_id', None)
    session.pop('user_name', None)
    return redirect(url_for('main.index'))

@bp.route('/register/', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        form = request.form
        errors = validate_form(form)

        if errors:
            return render_template('pages/register.html', errors=errors, values=form)

        if not create_user(form['user_id'], form['user_pwd'], form['user_email']):
            errors = {'user_id': '이미 사용 중인 아이디입니다.'}
            return render_template('pages/register.html', errors=errors, values=form)

        return redirect(url_for('main.login'))

    return render_template('pages/register.html', errors={}, values={})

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