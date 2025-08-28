# utils/email_util.py

import random
import string
from flask import current_app
from flask_mail import Mail, Message

# 이 파일은 메인 앱 파일(__init__.py)에서 Mail(app)으로 초기화된
# mail 객체를 사용한다고 가정할게.
# from .. import mail 과 같이 가져와야 해.
# 여기서는 간단히 보여주기 위해 Mail 객체를 직접 생성할게.

def generate_code(length=6):
    """6자리 숫자 인증 코드를 생성합니다."""
    return "".join(random.choices(string.digits, k=length))

def send_verification_email(recipient_email, code):
    """인증 코드를 담아 이메일을 발송합니다."""
    mail = Mail(current_app)
    try:
        msg = Message(
            subject="[회원가입] 이메일 인증 코드입니다.",
            sender=current_app.config['MAIL_USERNAME'],
            recipients=[recipient_email]
        )
        msg.body = f"인증 코드는 [{code}] 입니다. 5분 내에 입력해주세요."
        mail.send(msg)
        return True
    except Exception as e:
        print(f"이메일 발송 실패: {e}")
        return False