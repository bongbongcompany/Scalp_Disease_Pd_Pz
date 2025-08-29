import random
import string
from flask import current_app, session  # session 추가
from flask_mail import Message
from app import mail  # 👈 __init__.py의 mail 객체를 가져오기!

SESS_EMAIL = "email_target"
SESS_CODE  = "email_code"

def generate_code(length=6):
    """6자리 숫자 인증 코드를 생성합니다."""
    return "".join(random.choices(string.digits, k=length))

def verify_email_code(input_email: str, input_code: str) -> tuple[bool, str]:
    """세션에 저장된 이메일/코드와 대조"""
    sess_email = session.get(SESS_EMAIL)
    sess_code  = session.get(SESS_CODE)

    if not sess_email or not sess_code:
        return False, "인증코드를 먼저 발송해주세요."
    if (input_email or "").strip() != sess_email:
        return False, "인증코드를 받은 이메일과 다릅니다."
    if (input_code or "").strip() != sess_code:
        return False, "인증코드가 올바르지 않습니다."
    return True, ""

def send_verification_email(recipient_email, code):
    """인증 코드를 담아 이메일을 발송합니다."""
    try:
        msg = Message(
            subject="[HiMo] 회원가입 이메일 인증 코드입니다.",
            sender=current_app.config['MAIL_USERNAME'],
            recipients=[recipient_email]
        )
        msg.body = f"인증 코드는 [{code}] 입니다. 5분 내에 입력해주세요."
        
        # 👇 이제 __init__.py에서 가져온 mail 객체를 사용
        mail.send(msg)
        return True, "인증코드를 발송했습니다."
    except Exception as e:
        # 터미널에 에러 로그를 출력해서 원인을 쉽게 파악할 수 있게 함
        print(f"이메일 발송 실패: {e}")
        return False, "이메일 발송에 실패했습니다. 잠시 후 다시 시도해주세요."

def send_email_code(email):
    """인증 코드를 생성, 세션에 저장 후 이메일로 발송하는 전체 프로세스."""
    code = generate_code()
    
    # 생성된 코드를 세션에 저장
    session['verification_code'] = code
    session['verification_email'] = email
    
    # 이메일 발송 함수 호출
    return send_verification_email(email, code)