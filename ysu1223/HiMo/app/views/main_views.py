from flask import Blueprint, render_template, request, jsonify, url_for, redirect, current_app, flash, session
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

bp = Blueprint('main', __name__, url_prefix='/')

# --- CSV 데이터 로드 함수 ---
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

# --- 메인 페이지 라우트 ---
@bp.route('/')
def index():
    return render_template('index.html') 

# --- 기능 페이지 라우트 ---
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
    df = load_places_data()
    return jsonify(df.to_dict(orient='records'))

@bp.route('/model-intro/')
def model_intro():
    return render_template('pages/model_intro.html')

@bp.route('/shopping/')
def shopping():
    products = load_products()
    return render_template('pages/shopping.html', products=products)

# --- 인증 관련 라우트 ---
@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = auth_util.find_user_by_email(email)

        if not user or not auth_util.check_password(password, user['password']):
            flash('이메일 또는 비밀번호가 올바르지 않습니다.')
            return redirect(url_for('main.login'))
        if not user['is_verified']:
            flash('이메일 인증을 먼저 완료해주세요.')
            return redirect(url_for('main.verify_email', email=email))
            
        session.clear()
        session['user_id'] = user['user_id']
        return redirect(url_for('main.index'))
    
    return render_template('auth/login.html')

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user_id = request.form['user_id']
        user_name = request.form['user_name']
        password = request.form['password']
        email = request.form['email']

        if auth_util.find_user_by_id(user_id):
            flash("이미 사용 중인 아이디입니다.")
            return redirect(url_for('main.register'))
        if auth_util.find_user_by_email(email):
            flash("이미 가입된 이메일입니다.")
            return redirect(url_for('main.register'))

        hashed_password = auth_util.hash_password(password)
        verification_code = email_util.generate_code()
        email_util.send_verification_email(email, verification_code)
        auth_util.insert_user(user_id, user_name, hashed_password, email, verification_code)
        
        return redirect(url_for('main.verify_email', email=email))
    
    return render_template('auth/register.html')

@bp.route('/verify', methods=['GET', 'POST'])
def verify_email():
    if request.method == 'POST':
        email = request.form['email']
        code = request.form['code']
        user = auth_util.find_user_by_email(email)

        if user:
            db_code = user['verification_code']
            print("--- 디버깅 정보 ---")
            print(f"사용자 입력 코드: '{code}' (타입: {type(code)})")
            print(f"DB 저장 코드: '{db_code}' (타입: {type(db_code)})")
            print(f"두 코드는 일치하는가? {code == db_code}")
            print("--------------------")
        else:
            print("--- 디버깅 정보 ---")
            print(f"'{email}'에 해당하는 사용자를 찾을 수 없음")
            print("--------------------")
        
        if user and user['verification_code'] == code:
            auth_util.set_user_verified(email)
            flash('인증이 완료되었습니다. 로그인해주세요.')
            return redirect(url_for('main.login'))
        else:
            flash('인증 코드가 올바르지 않습니다.')
            return redirect(url_for('main.verify_email', email=email))

    email = request.args.get('email')
    return render_template('auth/verify.html', email=email)

@bp.route('/check_id', methods=['POST'])
def check_id():
    user_id = request.json.get('user_id')
    if not user_id:
        return jsonify({'error': '아이디를 입력해주세요'}), 400
        
    user = auth_util.find_user_by_id(user_id)
    return jsonify({'available': not user})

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