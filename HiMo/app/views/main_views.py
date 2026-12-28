# app/views/main_views.py
from flask import Blueprint, render_template, request, jsonify, url_for, redirect, session, flash
# Flask-Login 사용 안 함 (세션 기반으로 통일)
# from flask_login import login_required

from ..data_util import load_models, encode_img, encode_meta, predicts, load_places_data
from ..db_util import (
    validate_form, create_user, get_user_info, set_user_info, check_password,
    update_user_password, delete_user, get_all_products, get_favorite,
    set_favorite, get_product_id_by_name, set_favorite_and_update_likes
)
from ..email_util import send_email_code, verify_email_code, clear_email_code, send_temp_password_email
from PIL import Image, UnidentifiedImageError

bp = Blueprint('main', __name__, url_prefix='/')

# --- 기본 페이지 ---
@bp.route('/')
def index():
    if session.get('user'):
        print(session.get('user')['user_id'])
    else:
        print("No user in session.")
    return render_template('index.html')

# --- 기타 페이지 ---
@bp.route('/chatbot/')
def chatbot():
    return render_template('pages/chatbot.html')

@bp.route("/diagnosis/", methods=["GET", "POST"])
def diagnosis():
    models = load_models()

    user = session.get('user') or {}
    values = {
        'age':     user.get('age', 'age20'),
        'gender':  user.get('gender', 'male'),
        'shampoo': user.get('shampoo', 's_1_1'),
        'perm':    user.get('perm', 'p_0'),
        'dye':     user.get('dye', 'd_0'),
    }

    if request.method == "POST":
        x_img, preview_uri = encode_img(request.files.get("image"))
        x_meta = encode_meta(request.form)
        results = predicts(models, x_img, x_meta)

        values['age']     = request.form.get('age')
        values['gender']  = request.form.get('gender')
        values['shampoo'] = request.form.get('shampoo')
        values['perm']    = request.form.get('perm')
        values['dye']     = request.form.get('dye')

        if user:
            user.update(values)
            for idx, res in enumerate(results, start=1):
                user[f'diagnosis{idx}'] = 1 if res['prob'] > 0.5 else 0

            session['user'] = user
            session.modified = True
            set_user_info(user)

        return render_template("pages/diagnosis.html", values=values, results=results, image_url=preview_uri)

    return render_template("pages/diagnosis.html", values=values, results=None, image_url=None)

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

# --- 쇼핑 페이지 (페이지네이션 + 상품 불러오기만 유지) ---
ITEMS_PER_PAGE = 12

@bp.route('/shopping')
@bp.route('/shopping/')
def shopping():
    page = int(request.args.get('page', 1))

    rows = get_all_products()
    products = []
    for r in rows:
        products.append({
            'product_id': r['product_id'],
            'name': r['product_name'],
            'ingredient': r.get('main_ingredient') or '',
            'problem': r.get('category') or '',
            'price': r.get('price'),
            'url': r.get('link') or '#',
            'likes': r.get('likes', 0),
        })

    # 로그인 유저의 찜 상태 표시
    favorite_ids = set()
    user = session.get('user')
    if user:
        fav_rows = get_favorite(user['user_id'])  # p.* 결과
        favorite_ids = {it['product_id'] for it in fav_rows}
    for p in products:
        p['is_favorited'] = p['product_id'] in favorite_ids

    # 인기 TOP 8 (likes 내림차순 → product_id 내림차순 보조정렬)
    top8_ids = {
        x['product_id'] for x in sorted(products, key=lambda v: (v.get('likes', 0), v['product_id']), reverse=True)[:8]
    }
    for p in products:
        p['recommended'] = p['product_id'] in top8_ids

    # 페이징
    total_pages = (len(products) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    start = (page - 1) * ITEMS_PER_PAGE
    end = start + ITEMS_PER_PAGE
    paginated = products[start:end]

    return render_template(
        "pages/shopping.html",
        products=paginated,
        page=page, total_pages=total_pages, ITEMS_PER_PAGE=ITEMS_PER_PAGE,
        is_logged_in=bool(user),
    )

# --- 찜하기 API (세션 기반) ---
@bp.route('/favorite', methods=['POST'])
@bp.route('/favorite/', methods=['POST'])
def favorite():
    user = session.get('user')
    if not user:
        return jsonify({'status': 'error', 'message': '로그인 필요'}), 401

    data = request.get_json() or {}
    user_id = user['user_id']

    # product_id 우선 사용, 없으면 이름으로 조회(가능하면 id 쓰는 걸 권장)
    product_id = data.get('product_id')
    if not product_id:
        product_name = data.get('product_name')
        product_id = get_product_id_by_name(product_name)

    if not product_id:
        return jsonify({'status': 'error', 'message': '상품 없음'})

    will_fav = bool(data.get('value', True))  # True=좋아요/추가, False=해제
    delta = set_favorite_and_update_likes(user_id, int(product_id), will_fav)

    return jsonify({'status': 'success', 'delta': delta})

# --- 마이페이지: 찜 목록만 표시 (장바구니 제거) ---
@bp.route('/Mypage/')
def Mypage():
    user = session.get('user')
    if not user:
        return redirect(url_for('main.login'))

    user_id = user.get('user_id')
    favorite_products = get_favorite(user_id)
    return render_template('pages/Mypage.html', user=user, favorites=favorite_products)

# --- 비밀번호 변경/탈퇴 ---
@bp.route('/change-password/', methods=['POST'])
def change_password():
    user = session.get('user')
    if not user:
        flash('사용자 정보를 찾을 수 없습니다.', 'error')
        return redirect(url_for('main.login'))

    user_info = get_user_info(user.get('user_id'))

    form = request.form
    before_pwd = (form.get('before_pwd') or '').strip()
    user_pwd = (form.get('user_pwd') or '').strip()
    user_pwd_confirm = (form.get('user_pwd_confirm') or '').strip()

    e = validate_form({'user_pwd': before_pwd})
    errors = ({'before_pwd': e['user_pwd']} if e.get('user_pwd') else {})
    errors.update(validate_form({'user_pwd': user_pwd, 'user_pwd_confirm': user_pwd_confirm}))

    if errors:
        return render_template('pages/Mypage.html', user=user_info, errors=errors)

    if not check_password(before_pwd, user_info['user_pwd']):
        errors = {'before_pwd': '현재 비밀번호가 올바르지 않습니다.'}
        return render_template('pages/Mypage.html', user=user_info, errors=errors)

    update_user_password(user_info['user_id'], user_pwd)
    flash('비밀번호가 성공적으로 변경되었습니다.', 'success')
    return redirect(url_for('main.Mypage'))

@bp.route('/delete-account/', methods=['POST'])
def delete_account():
    user = session.get('user')
    if not user:
        flash('사용자 정보를 찾을 수 없습니다.', 'error')
        return redirect(url_for('main.login'))

    user_info = get_user_info(user.get('user_id'))
    user_pwd = (request.form.get('user_pwd') or '').strip()

    errors = validate_form({'user_pwd': user_pwd})
    if errors:
        errors['user_pwd_delete'] = errors.pop('user_pwd')
        return render_template('pages/Mypage.html', user=user_info, errors=errors)

    if not check_password(user_pwd, user_info.get('user_pwd')):
        flash('비밀번호가 올바르지 않아 계정을 삭제할 수 없습니다.', 'error')
        return redirect(url_for('main.Mypage'))

    delete_user(user.get('user_id'))
    session.clear()
    print("회원 탈퇴 완료, 세션 초기화")
    flash('회원 탈퇴가 완료되었습니다.', 'success')
    return redirect(url_for('main.index'))

# --- 인증/계정 ---
@bp.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        form = request.form
        errors = validate_form(form)
        if errors:
            return render_template('pages/login.html', errors=errors, values=form)

        user = get_user_info(request.form.get('user_id'))
        if not user:
            errors = {'user_id': '존재하지 않는 아이디입니다.'}
            return render_template('pages/login.html', errors=errors, values=form)
        elif not user['active']:
            errors = {'user_id': '비활성화된 아이디 입니다. 관리자에게 문의하세요.'}
            return render_template('pages/login.html', errors=errors, values=form)

        if not check_password(request.form.get('user_pwd', ''), user['user_pwd']):
            errors = {'user_pwd': '비밀번호가 올바르지 않습니다.'}
            return render_template('pages/login.html', errors=errors, values=form)

        session.clear()
        session['user'] = user
        return redirect(url_for('main.index'))

    return render_template('pages/login.html', errors={}, values={})

@bp.route('/signup/', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        form = request.form

        if form.get('action') == 'send_code':
            print("이메일 인증코드 발송 요청")
            email = (form.get('user_email') or '').strip()
            email_errors = validate_form({'user_email': email})
            if email_errors:
                return render_template('pages/signup.html',
                                       errors=email_errors, values=form,
                                       is_email_verified=False)
            ok, msg = send_email_code(form.get('user_email'))
            print(f"이메일 인증 전송({ok}): " + msg)
            if not ok:
                return render_template('pages/signup.html',
                                       errors={'user_email': msg}, values=form,
                                       is_email_verified=False)
            return render_template('pages/signup.html',
                                   errors={}, values=form, is_email_verified=False)

        if form.get('action') == 'signup':
            print("회원가입 요청")
            errors = validate_form(form)
            ok, msg = verify_email_code(form.get('user_email'), form.get('email_code'))
            print(f"이메일 인증 전송({ok}): " + msg)
            if not ok:
                errors['email_code'] = msg

            if errors:
                return render_template('pages/signup.html',
                                       errors=errors, values=form, is_email_verified=ok)

            if not create_user(form.get('user_id'), form.get('user_pwd'), form.get('user_email')):
                return render_template('pages/signup.html',
                                       errors={'user_id': '이미 사용 중인 아이디입니다.'},
                                       values=form, is_email_verified=ok)

            clear_email_code()
            return redirect(url_for('main.login'))

    return render_template('pages/signup.html', errors={}, values={}, is_email_verified=False)

@bp.route('/api/send-code', methods=['POST'])
def send_code_api():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip()
    errors = validate_form({'user_email': email})
    if errors:
        return jsonify({'message': errors['user_email']}), 400

    ok, msg = send_email_code(email)
    return jsonify({'message': msg}), 200 if ok else 500
@bp.route('/logout/')
def logout():
    session.pop('user', None)
    session.clear()
    return redirect(url_for('main.index'))

@bp.route('/find_pwd/', methods=['GET', 'POST'])
def find_pwd():
    if request.method == 'POST':
        print("임시 비밀번호 발송 요청")
        form = request.form
        user_id = (form.get('user_id') or '').strip()
        email = (form.get('email') or '').strip()

        errors = validate_form({'user_id': user_id, 'user_email': email})
        if errors:
            print("폼 검증 오류:", errors)
            return render_template('pages/find_pwd.html', errors=errors, values=form)

        user = get_user_info(user_id)
        if not user or (user.get('email') or '') != email:
            flash('입력하신 정보와 일치하는 사용자가 없습니다.', 'error')
            return render_template('pages/find_pwd.html', errors={}, values=form)

        is_sent, temp_password = send_temp_password_email(email)
        if not is_sent or not temp_password:
            flash('이메일 발송에 실패했습니다.', 'error')
            return render_template('pages/find_pwd.html', errors={}, values=form)

        update_user_password(user_id, temp_password)
        flash('가입하신 이메일로 임시 비밀번호를 발송했습니다.', 'success')
        return render_template('pages/find_pwd.html', errors={}, values={})

    return render_template('pages/find_pwd.html', errors={}, values={})

# --- 질환 정보 페이지 ---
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
