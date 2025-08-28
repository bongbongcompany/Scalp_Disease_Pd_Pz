import bcrypt
# 네가 사용하는 DB 라이브러리를 사용해야 해 (여기서는 예시)
from ..db import db_util 

# 비밀번호 해싱/체크 함수 (이건 그대로 사용)
def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

def check_password(password, hashed_password):
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

# --- 여기서부터 수정 및 추가 ---

def insert_user(user_id, user_name, hashed_password, email, verification_code):
    """사용자 정보와 인증 코드를 DB에 저장합니다."""
    # is_verified의 기본값은 FALSE
    sql = """
        INSERT INTO users (user_id, user_name, password, email, verification_code, is_verified)
        VALUES (%s, %s, %s, %s, %s, FALSE)
    """
    db_util.execute(sql, (user_id, user_name, hashed_password, email, verification_code))
    return True

def find_user_by_email(email):
    """이메일로 사용자를 찾습니다."""
    sql = "SELECT * FROM users WHERE email = %s"
    return db_util.fetchone(sql, (email,))

def set_user_verified(email):
    """사용자의 is_verified 상태를 TRUE로 변경합니다."""
    sql = "UPDATE users SET is_verified = TRUE, verification_code = NULL WHERE email = %s"
    db_util.execute(sql, (email,))
    return True