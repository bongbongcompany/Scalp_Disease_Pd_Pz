# app/views/main_views.py

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from ..data_util import load_models, encode_img, encode_meta, predicts, load_places_data
<<<<<<< HEAD
from ..db_util import validate_form, create_user, get_user_info, set_user_info, check_password, update_user_password, delete_user 
=======
from ..db_util import validate_form, create_user, get_user_info, check_password, update_user_password, delete_user , set_user_info
>>>>>>> 4b223d3d6515123e6e264247a080a987426b6a21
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
    print("비밀번호 변경 요청")
    form = request.form
    current_pwd = form.get('current_pwd')
    new_pwd = form.get('new_pwd')
    confirm_pwd = form.get('confirm_pwd')

    pwd_errors = validate_form({'user_pwd': new_pwd, 'user_pwd_confirm': confirm_pwd})

    if pwd_errors.get('user_pwd'):
        print("비밀번호 유효성 오류:", pwd_errors['user_pwd'])
        flash(pwd_errors['user_pwd'], 'error')
        return redirect(url_for('main.Mypage'))
    if pwd_errors.get('user_pwd_confirm'):
        print("비밀번호 확인 오류:", pwd_errors['user_pwd_confirm'])
        flash(pwd_errors['user_pwd_confirm'], 'error')
        return redirect(url_for('main.Mypage'))

    user = get_user_info(session.get('user', {}).get('user_id'))
    if not user or not check_password(current_pwd, user.get('user_pwd')):
        print("현재 비밀번호가 올바르지 않음")
        flash('현재 비밀번호가 올바르지 않습니다.', 'error')
        return redirect(url_for('main.Mypage'))

    update_user_password(user['user_id'], new_pwd)


    print("비밀번호 변경 성공")
    flash('비밀번호가 성공적으로 변경되었습니다.', 'success')
    return redirect(url_for('main.Mypage'))

@bp.route('/delete-account/', methods=['POST'])
def delete_account():
    user = session.get('user')
    if not user:
        return redirect(url_for('main.login'))

    user_pwd = request.form.get('user_pwd')

    if not check_password(user_pwd, user.get('user_pwd')):
        flash('비밀번호가 올바르지 않아 계정을 삭제할 수 없습니다.', 'error')
        return redirect(url_for('main.Mypage'))

    delete_user(user.get('user_id'))
    
    session.clear()
    flash('회원 탈퇴가 완료되었습니다. 이용해주셔서 감사합니다.', 'success')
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