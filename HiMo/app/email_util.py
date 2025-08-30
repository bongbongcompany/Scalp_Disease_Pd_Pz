# app/email_util.py
import random
import string
from flask import current_app, session
from flask_mail import Message
from app import mail

SESS_EMAIL = "email_target"
SESS_CODE  = "email_code"

def _gen_code(n: int = 6) -> str:
    return "".join(random.choices(string.digits, k=n))

def send_email_code(recipient_email: str) -> tuple[bool, str]:
    """코드 생성 → 세션 저장 → 메일 발송"""
    if not recipient_email:
        return False, "이메일을 입력해주세요."

    code = _gen_code(6)
    session[SESS_EMAIL] = recipient_email.strip()
    session[SESS_CODE]  = code

    try:
        msg = Message(
            subject="[HiMo] 회원가입 이메일 인증 코드",
            sender=current_app.config.get("MAIL_USERNAME"),
            recipients=[recipient_email],
            body=f"인증 코드는 [{code}] 입니다."
        )
        mail.send(msg)
        return True, f"{recipient_email} 로 인증코드를 보냈습니다."
    except Exception as e:
        clear_email_code()
        return False, f"이메일 발송에 실패했습니다. 관리자에게 문의하세요."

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

def clear_email_code() -> None:
    """세션 정리(성공 후 호출 권장)"""
    session.pop(SESS_EMAIL, None)
    session.pop(SESS_CODE, None)

def send_temp_password_email(to_email: str) -> tuple[bool, str]:
    """
    지정된 이메일 주소로 임시 비밀번호를 발송합니다. (Flask-Mail 사용)
    """
    temp_password = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    try:
        # 이메일 제목과 HTML 본문 내용 설정
        subject = "[HiMo] 임시 비밀번호 안내"
        html_body = f"""
        <html>
        <body>
            <h2>[HiMo] 임시 비밀번호 안내입니다.</h2>
            <p>요청하신 임시 비밀번호는 아래와 같습니다.</p>
            <p style="font-size: 24px; font-weight: bold; color: #ef8376; border: 1px solid #ddd; padding: 15px; display: inline-block;">
                {temp_password}
            </p>
            <p>위 비밀번호로 로그인하신 후, 반드시 '내 정보' 페이지에서 새로운 비밀번호로 변경해주세요.</p>
            <br>
            <p>감사합니다.</p>
        </body>
        </html>
        """

        # Message 객체 생성
        msg = Message(
            subject=subject,
            sender=current_app.config.get("MAIL_USERNAME"),
            recipients=[to_email],
            html=html_body
        )
        mail.send(msg)
        return True, temp_password

    except Exception as e:
        print(f"!!! 임시 비밀번호 이메일 발송 실패: {e}")
        return False, temp_password