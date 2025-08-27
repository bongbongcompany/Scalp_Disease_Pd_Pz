# app/views/main_views.py

from flask import Blueprint, render_template, request, redirect, url_for
from ..data_util import (
    load_models,
    encode_img,
    encode_meta,
    predicts,
    load_places_data
)
from ..db_util import validate_signup_form, create_user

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

@bp.route('/map/')
def care_map():
    places = load_places_data('seoul_places.csv')
    return render_template('pages/map.html', places=places)

@bp.route('/model-intro/')
def model_intro():
    return render_template('pages/model_intro.html')

@bp.route('/shopping/')
def shopping():
    return render_template('pages/shopping.html')

@bp.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # --- 여기에 실제 로그인 처리 로직 추가 ---
        # 예: user_id = request.form.get('user_id')
        #     password = request.form.get('password')
        #     ... (DB에서 사용자 정보 확인 및 세션 처리) ...
        return redirect(url_for('main.index')) # 로그인 성공 시 메인 페이지로
    return render_template('pages/login.html')

@bp.route('/signup/', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        form = request.form
        errors = validate_signup_form(form)

        if errors:
            return render_template('pages/signup.html', errors=errors, values=form)

        if not create_user(form['user_id'], form['user_pwd'], form['user_email']):
            # DB 중복 등 실패 처리
            return render_template('pages/signup.html',
                                   errors={'user_id': '이미 사용 중인 아이디입니다.'},
                                   values=form)

        return redirect(url_for('main.login'))

    return render_template('pages/signup.html', errors={}, values={})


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