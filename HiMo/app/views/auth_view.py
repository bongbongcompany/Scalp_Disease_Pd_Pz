from flask import Blueprint, render_template, redirect, url_for
from flask import request, session

from werkzeug.security import generate_password_hash, check_password_hash

from ..db import auth_util

auth_bp = Blueprint('auth', __name__, url_prefix="/auth")

@auth_bp.route('/signup/', methods=['GET', 'POST'])  # 회원가입
def signup():    
    if request.method.lower() == 'get':
        return render_template("auth/signup.html")
    else:
        # 데이터 읽기
        member_id = request.form.get('memberid') # <input ... name='memberid' 요소의 데이터 읽기
        email = request.form.get('email') # <input ... name='email' 요소의 데이터 읽기
        passwd = request.form.get('passwd') # <input ... name='passwd' 요소의 데이터 읽기
        print(f"{member_id} / {email} / {passwd}")

        # 처리 : 데이터베이스에 데이터 저장
        passwd_hash = generate_password_hash(passwd) # 복원 불가능한 암호화
        auth_util.insert_member([member_id, passwd_hash, email])

        # 응답 : 로그인 화면으로 이동
        return redirect(url_for('auth.signin'))

@auth_bp.route('/signin/', methods=['GET', 'POST'])  # 로그인
def signin():
    if request.method.lower() == 'get':
        return render_template("auth/signin.html")
    else:
        member_id = request.form.get('memberid') # <input ... name='memberid' 요소의 데이터 읽기
        passwd = request.form.get('passwd') # <input ... name='passwd' 요소의 데이터 읽기
        print(f"{member_id} / {passwd}")

        # 1. member_id로 데이터베이스에서 member 조회 --> 있으면 2번으로, 없으면 로그인 실패
        member = auth_util.select_member_by_id(member_id)        
        print(member)
        if not member: # member_id로 조회된 데이터가 없는 경우 (잘못된 아이디)
            return render_template('auth/signin.html')
        
        # 2. passwd 비교 --> 같은면 로그인 성공, 다르면 로그인 실패
        if not check_password_hash(member[1], passwd): # generate_password_hash로 생성된 암호는 check_password_hash로 비교해야 합니다.
            return render_template('auth/signin.html')
        
        session['loginuser'] = member_id # 로그인 처리 : 세션에 로그인 관련 데이터 저장
        
        # return render_template("index.html")
        return redirect( url_for('main.index') )
    

@auth_bp.route('/signout/', methods=['GET'])
def signout():
    # session['loginuser'] = None
    # del session['loginuser']  # session에서 loginuser 제거
    session.clear()             # session에서 모든 데이터 제거

    return redirect( url_for('main.index') )

