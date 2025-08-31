# app/views/main_views.py
from flask import Blueprint, render_template, request, jsonify, url_for, redirect, current_app, session, flash
from flask_login import login_required, current_user, login_user
from ..data_util import load_models, encode_img, encode_meta, predicts, load_places_data
from ..db_util import validate_form, create_user, get_user_info, set_user_info, check_password, update_user_password, delete_user, get_all_products
from ..email_util import send_email_code, verify_email_code, clear_email_code, send_temp_password_email
from PIL import Image, UnidentifiedImageError

bp = Blueprint('main', __name__, url_prefix='/')

# --- 라우트 함수들 ---
def load_products():
    rows = get_all_products()  # 딕셔너리 리스트라고 가정

    products = []
    for row in rows:
        product = {
            'name': row['product_name'],
            'problem': row['category'],
            'ingredient': row['main_ingredients'],  # 수정된 컬럼명
            'price': row['price'],
            'url': row['link'],  # 수정된 컬럼명
            'recommended': False,  # DB에 없으니 기본값 False
            'likes': 0  # DB에 없으니 기본값 0
        }
        products.append(product)

    # 상위 8개 추천 처리 (likes가 없으면 그냥 앞 8개)
    for i, product in enumerate(products):
        product['recommended'] = (i < 8)

    return products
@bp.route('/')
def index():
    if session.get('user'):
        print(session.get('user')['user_id'])
    else:
        print("No user in session.")
    return render_template('index.html')

# --- pages 폴더 내의 페이지들 ---

@bp.route('/chatbot/')
def chatbot():
    return render_template('pages/chatbot.html')

# main_views.py

@bp.route("/diagnosis/", methods=["GET", "POST"])
def diagnosis():
    # [버전 2의 장점] 로그인한 사용자의 이전 선택값을 불러오거나, 기본값을 설정합니다.
    user = session.get('user') or {}
    values = {
        'age':     user.get('age', 'age30'), # 기본값을 30대로 변경
        'gender':  user.get('gender', 'male'),
        'shampoo': user.get('shampoo', 's_1_1'),
        'perm':    user.get('perm', 'p_1'), # 기본값을 '안 함'으로 변경
        'dye':     user.get('dye', 'd_1'),   # 기본값을 '안 함'으로 변경
    }
        
    if request.method == "POST":
        # [버전 1의 장점] 이미지 파일에 대한 안정성 검사를 먼저 수행합니다.
        file = request.files.get("image")

        if not file or file.filename == "":
            flash("⚠️ 이미지를 업로드해주세요.")
            # 사용자가 선택했던 값들을 그대로 유지하며 페이지를 다시 보여줍니다.
            return render_template("pages/diagnosis.html", results=None, values=request.form)

        try:
            # 파일 스트림을 읽은 후, 다시 처음으로 되돌려 놓아야 다른 곳에서 또 읽을 수 있습니다.
            file.stream.seek(0)
            img = Image.open(file.stream)
            img.verify()
            file.stream.seek(0) # 다음 사용을 위해 스트림 위치를 다시 리셋
        except UnidentifiedImageError:
            flash("⚠️ 유효하지 않은 이미지 파일입니다. (JPG, PNG 등)")
            return render_template("pages/diagnosis.html", results=None, values=request.form)

        # 안정성 검사를 통과하면, 핵심 로직을 실행합니다.
        models = load_models()
        x_img, preview_uri = encode_img(file)
        x_meta = encode_meta(request.form)
        results = predicts(models, x_img, x_meta)
        
        # [버전 2의 장점] 로그인한 경우, 진단에 사용된 값과 결과를 세션 및 DB에 저장합니다.
        if user:
            user['age']      = request.form.get('age')
            user['gender']   = request.form.get('gender')
            user['shampoo']  = request.form.get('shampoo')
            user['perm']     = request.form.get('perm')
            user['dye']      = request.form.get('dye')
            
            # 진단 결과도 저장 (예시)
            for idx, res in enumerate(results, start=1):
                user[f'diagnosis{idx}'] = 1 if res['prob'] > 0.5 else 0

            session['user'] = user
            session.modified = True
            set_user_info(user) 
            
        # 사용자가 선택한 값을 그대로 유지하기 위해 request.form을 values로 전달합니다.
        return render_template("pages/diagnosis.html", results=results, image_url=preview_uri, values=request.form)

    # GET 요청 (페이지 첫 방문 시)
    return render_template("pages/diagnosis.html", values=values, results=None, image_url=None)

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
# main_views.py (또는 shopping 라우트가 있는 곳)
@bp.route('/shopping')
def shopping():
    page = int(request.args.get('page', 1))
    ITEMS_PER_PAGE = 8

    products = get_all_products()

    # 로그인한 유저가 찜한 product_id 리스트
    favorite_ids = set()
    if current_user.is_authenticated:
        favorites = get_favorite(current_user.user_id)
        favorite_ids = {item['product_id'] for item in favorites}

    # 각 product에 찜 여부 추가
    for p in products:
        p['is_favorited'] = p['product_id'] in favorite_ids

    # 페이징
    total_pages = (len(products) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    start = (page - 1) * ITEMS_PER_PAGE
    end = start + ITEMS_PER_PAGE
    paginated = products[start:end]

    return render_template("pages/shopping.html",
                           products=paginated,
                           page=page,
                           total_pages=total_pages,
                           ITEMS_PER_PAGE=ITEMS_PER_PAGE)
# 찜하기 /장바구니 DB 저장기능 * 
from ..db_util import set_favorite, add_to_cart, get_product_id_by_name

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
    user = session.get('user')
    if not user:
        return redirect(url_for('main.login'))

    user_id = user.get('user_id')
    favorite_products = get_favorite(user_id)
    cart_products = get_cart(user_id)

    return render_template('pages/Mypage.html',
                           user=user,
                           favorites=favorite_products,
                           cart_items=cart_products)
@bp.route('/change-password/', methods=['POST'])
def change_password():
    user = session.get('user')
    if not user:
        flash('사용자 정보를 찾을 수 없습니다.', 'error')
        return redirect(url_for('main.login'))
    
    user_info = get_user_info(user.get('user_id'))

    form = request.form
    before_pwd = (form.get('before_pwd') or '').strip()
    user_pwd     = (form.get('user_pwd') or '').strip()
    user_pwd_confirm = (form.get('user_pwd_confirm') or '').strip()

    # 1) 필드 단위 검증 (입력 칸 아래에 표시할 에러)
    e = validate_form({'user_pwd': before_pwd})
    errors = ({'before_pwd': e['user_pwd']} if e.get('user_pwd') else {})
    errors.update(validate_form({'user_pwd': user_pwd, 'user_pwd_confirm': user_pwd_confirm}))

    if errors:
        # 같은 페이지에서 바로 에러를 보여주기 위해 렌더링 (리다이렉트 X)
        return render_template('pages/Mypage.html', user=user_info, errors=errors)

    # 2) 현재 비밀번호 확인 (DB의 해시로 검증)
    if not check_password(before_pwd, user_info['user_pwd']):
        # 현재 비밀번호가 틀린 것도 해당 입력칸 아래에 붙이기
        errors = {'before_pwd': '현재 비밀번호가 올바르지 않습니다.'}
        return render_template('pages/Mypage.html', user=user_info, errors=errors)

    # 3) 비밀번호 변경
    update_user_password(user_info['user_id'], user_pwd)

    # 4) 성공 flash → 상단에 초록 박스로 노출
    flash('비밀번호가 성공적으로 변경되었습니다.', 'success')
    return redirect(url_for('main.Mypage'))

@bp.route('/delete-account/', methods=['POST'])
def delete_account():
    user = session.get('user')
    if not user:
        flash('사용자 정보를 찾을 수 없습니다.', 'error')
        return redirect(url_for('main.login'))
    
    user_info = get_user_info(user.get('user_id'))
    user_pwd     = (request.form.get('user_pwd') or '').strip()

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
# --- 인증 관련 라우트 ---

@bp.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        form = request.form
        errors = validate_form(form)
        if errors:
            return render_template('pages/login.html', errors=errors, values=form)

        user = get_user_info(request.form.get('user_id'))
        if not user:
            errors={'user_id': '존재하지 않는 아이디입니다.'}
            return render_template('pages/login.html', errors=errors, values=form)

        if not check_password(request.form.get('user_pwd',''), user['user_pwd']):
            errors={'user_pwd': '비밀번호가 올바르지 않습니다.'}
            return render_template('pages/login.html', errors=errors, values=form)
        # 정보 저장 - 로그인 유지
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

            # 수정된 부분: clear_email_code() 추가
            clear_email_code()
            return redirect(url_for('main.login'))

    return render_template('pages/signup.html', errors={}, values={}, is_email_verified=False)

@bp.route('/logout/')
def logout():
    # 세션에서 사용자 정보 삭제
    session.pop('user', None)
    session.clear()
    return redirect(url_for('main.index'))

@bp.route('/find_pwd/', methods=['GET', 'POST'])
def find_pwd():
    if request.method == 'POST':
        print("임시 비밀번호 발송 요청")
        form = request.form
        user_id = (form.get('user_id') or '').strip()
        email   = (form.get('email') or '').strip()

        # 1) 서버측 기본 검증 (전달 키만 검사)
        errors = validate_form({'user_id': user_id, 'user_email': email})
        if errors:
            print("폼 검증 오류:", errors)
            return render_template('pages/find_pwd.html', errors=errors, values=form)

        # 2) 사용자/이메일 일치 확인 (이메일 대소문자/공백 보정)
        user = get_user_info(user_id)
        if not user or (user.get('email') or '') != email:
            flash('입력하신 정보와 일치하는 사용자가 없습니다.', 'error')
            return render_template('pages/find_pwd.html', errors={}, values=form)

        # 3) 임시 비밀번호 메일 발송 (헬퍼가 비밀번호를 만들어 보내고, (성공여부, temp_password)를 반환한다고 가정)
        is_sent, temp_password = send_temp_password_email(email)
        if not is_sent or not temp_password:
            flash('이메일 발송에 실패했습니다.', 'error')
            return render_template('pages/find_pwd.html', errors={}, values=form)

        # 4) 메일 발송 성공 시 DB에 반영
        update_user_password(user_id, temp_password)

        # 5) 안내 후 로그인으로
        flash('가입하신 이메일로 임시 비밀번호를 발송했습니다.', 'success')
        return render_template('pages/find_pwd.html', errors={}, values={})

    # GET
    return render_template('pages/find_pwd.html', errors={}, values={})


# 추가된 부분 3: send_code_api 라우트 전체 추가
@bp.route('/api/send-code', methods=['POST'])
def send_code_api():
    data = request.get_json()
    email = data.get('email')

    if not email:
        return jsonify({'status': 'error', 'message': '이메일 주소를 입력하세요.'}), 400

    ok, msg = send_email_code(email) 
    
    if ok:
        return jsonify({'status': 'success', 'message': msg})
    else:
        return jsonify({'status': 'error', 'message': msg}), 500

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