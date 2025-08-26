from flask import Blueprint, render_template, request, redirect, url_for
from ..utils import auth_util, email_util

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/register', methods=['GET'])
def register_template():
    return render_template('auth/register.html')

@auth_bp.route('/register', methods=['POST'])
def register():
    user_id = request.form['user_id']
    user_name = request.form['user_name']
    password = request.form['password']
    email = request.form['email']
    
    # 이미 가입된 이메일인지 확인
    if auth_util.find_user_by_email(email):
        return "이미 가입된 이메일입니다."

    hashed_password = auth_util.hash_password(password)
    verification_code = email_util.generate_code()
    
    # 이메일 발송
    email_util.send_verification_email(email, verification_code)
    
    # DB에 '인증 안 됨' 상태로 사용자 정보 저장
    auth_util.insert_user(user_id, user_name, hashed_password, email, verification_code)
    
    # 인증 코드 입력 페이지로 이동
    return redirect(url_for('auth.verify_email', email=email))

@auth_bp.route('/verify', methods=['GET', 'POST'])
def verify_email():
    if request.method == 'POST':
        email = request.form['email']
        code = request.form['code']
        
        user = auth_util.find_user_by_email(email)
        
        if user and user['verification_code'] == code:
            # 인증 성공
            auth_util.set_user_verified(email)
            return redirect(url_for('main.index')) # 회원가입 완료 후 메인 페이지로
        else:
            # 인증 실패
            return "인증 코드가 올바르지 않습니다."

    # GET 요청: 인증 코드 입력 페이지 보여주기
    email = request.args.get('email')
    return render_template('auth/verify.html', email=email)