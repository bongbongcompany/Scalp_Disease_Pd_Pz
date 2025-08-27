# utils/email_util.py

import random
import string
from flask import current_app
from flask_mail import Mail, Message

def generate_code(length=6):
    """6자리 숫자 인증 코드를 생성합니다."""
    return "".join(random.choices(string.digits, k=length))

def send_verification_email(recipient_email, code):
    """인증 코드를 담아 이메일을 발송합니다."""
    # mail 객체는 메인 앱 파일(__init__.py)에서 초기화된 것을 사용한다고 가정
    # from .. import mail  <- 이런 식으로 가져와야 해
    mail = Mail(current_app)
    try:
        msg = Message(
            subject="[HiMo] 회원가입 이메일 인증 코드입니다.",
            sender=current_app.config['MAIL_USERNAME'],
            recipients=[recipient_email]
        )
        msg.body = f"인증 코드는 [{code}] 입니다. 5분 내에 입력해주세요."
        mail.send(msg)
        return True
    except Exception as e:
        print(f"이메일 발송 실패: {e}")
        return False