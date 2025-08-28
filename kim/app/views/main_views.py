# app/views/main_views.py

from flask import Blueprint, render_template, request, redirect, url_for
from ..data_util import load_models, encode_img, encode_meta, predicts, load_places_data
from ..db_util import validate_form, create_user, get_user_info, check_password
from ..email_util import send_email_code, verify_email_code, clear_email_code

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