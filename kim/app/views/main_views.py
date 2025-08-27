# app/views/main_views.py

from flask import Blueprint, render_template, request, redirect, url_for
from ..data_util import load_models, encode_img, encode_meta, predicts, load_places_data
from ..db_util import validate_form, create_user, get_user_info, check_password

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

@bp.route('/signup/', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        form = request.form
        errors = validate_form(form)

        if errors:
            return render_template('pages/signup.html', errors=errors, values=form)

        if not create_user(form['user_id'], form['user_pwd'], form['user_email']):
            errors = {'user_id': '이미 사용 중인 아이디입니다.'}
            return render_template('pages/signup.html', errors=errors, values=form)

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