# app/views/main_views.py

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from ..data_util import load_models, encode_img, encode_meta, predicts, load_places_data
from ..db_util import validate_form, create_user, get_user_info, set_user_info, check_id, check_password, update_user_password, delete_user 
from ..email_util import send_email_code, verify_email_code, clear_email_code, send_temp_password_email

# 'main'이라는 이름의 블루프린트 객체를 생성합니다.
bp = Blueprint('main', __name__, url_prefix='/')

# --- 최상위 페이지 ---
@bp.route('/')
def index():
    if session.get('user'):
        print(session.get('user')['user_id'])
    return render_template('index.html')

# --- pages 폴더 내의 페이지들 ---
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
        if user:
            user['age'] = request.form.get('age')
            user['gender']   = request.form.get('gender')
            user['shampoo']   = request.form.get('shampoo')
            user['perm']= request.form.get('perm')
            user['dye']= request.form.get('dye')
            for idx, res in enumerate(results, start=1):
                user[f'diagnosis{idx}'] = 1 if res['prob'] > 0.5 else 0

            session['user'] = user
            session.modified = True

            set_user_info(user) 
            
            
            
        return render_template("pages/diagnosis.html", values=values,  results=results, image_url=preview_uri)

    return render_template("pages/diagnosis.html", values=values, results=None, image_url=None)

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
            # ✅ 아이디/이메일 입력값
            user_id = (form.get('user_id') or '').strip()
            email   = (form.get('user_email') or '').strip()

            # 1) 형식 검증 (전달한 키만 검사)
            errors = {}
            errors.update(validate_form({'user_id': user_id}))
            errors.update(validate_form({'user_email': email}))

            # 2) 아이디 중복 검사 (형식 OK일 때만)
            if not errors and check_id(user_id):
                errors['user_id'] = '이미 사용 중인 아이디입니다.'

            # 3) 에러 있으면 같은 화면에서 표시
            if errors:
                return render_template('pages/signup.html',
                                       errors=errors,
                                       values=form,
                                       is_email_verified=False)

            # 4) 인증코드 발송
            ok, msg = send_email_code(email)
            print(f"이메일 인증 전송({ok}): {msg}")
            if not ok:
                return render_template('pages/signup.html',
                                       errors={'user_email': msg},
                                       values=form,
                                       is_email_verified=False)

            # 성공: 값 유지하고 다음 단계 진행
            return render_template('pages/signup.html',
                                   errors={},
                                   values=form,
                                   is_email_verified=False)

        if form.get('action') == 'signup':
            print("회원가입 요청")
            errors = validate_form(form)

            # 이메일 인증 결과 반영
            ok, msg = verify_email_code(form.get('user_email'), form.get('email_code'))
            print(f"이메일 인증 결과({ok}): {msg}")
            if not ok:
                errors['email_code'] = msg

            if errors:
                return render_template('pages/signup.html',
                                       errors=errors,
                                       values=form,
                                       is_email_verified=ok)

            # DB 생성 (중복일 경우 False 반환)
            if not create_user(form.get('user_id'), form.get('user_pwd'), form.get('user_email')):
                return render_template('pages/signup.html',
                                       errors={'user_id': '이미 사용 중인 아이디입니다.'},
                                       values=form,
                                       is_email_verified=ok)

            clear_email_code()
            return render_template('pages/signup.html',
                                   errors={},
                                   values={},
                                   is_email_verified=False,
                                   signup_success=True)

    return render_template('pages/signup.html', errors={}, values={}, is_email_verified=False)

@bp.route('/Mypage/')
def Mypage():
    user = session.get('user')
    if not user:
        return redirect(url_for('main.login'))

    return render_template('pages/Mypage.html', user=user)

@bp.route('/find_pwd/', methods=['GET', 'POST'])
def find_pwd():
#    if request.method == 'POST':
       # user_id = request.form.get('user_id')
       # email = request.form.get('email')
      #  user = get_user_info(user_id)

     #   if not user or user.get('email') != email:
     #       flash('입력하신 정보와 일치하는 사용자가 없습니다.', 'error')
      #      return redirect(url_for('main.find_pwd'))
#
     #   temp_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
     #   
    #    update_user_password(user_id, temp_password)
    #    print(f"임시 비밀번호 생성: {temp_password}")
#
    #    is_sent, message = send_temp_password_email(email, temp_password)
#
    #    if is_sent:
   #         flash('가입하신 이메일로 임시 비밀번호를 발송했습니다.', 'success')
   #         return redirect(url_for('main.login'))
#        else:
#            flash(message, 'error')
  #          return redirect(url_for('main.find_pwd'))
        
    return render_template('pages/find_pwd.html')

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
    print("회원 탈퇴 요청 처리")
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
    flash('회원 탈퇴가 완료되었습니다.', 'success')
    return redirect(url_for('main.index'))


@bp.route('/logout/')
def logout():
    # 세션에서 사용자 정보 삭제
    session.pop('user', None)
    return redirect(url_for('main.index'))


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