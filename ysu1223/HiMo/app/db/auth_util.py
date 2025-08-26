import bcrypt
# db_util.py 파일에서 필요한 함수들을 가져옵니다.
from ..db.db_util import fetchone, execute

def hash_password(password):
    """비밀번호를 해싱합니다."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

def check_password(password, hashed_password):
    """비밀번호가 일치하는지 확인합니다."""
    # hashed_password가 bytes 타입이 아닐 경우를 대비해 인코딩합니다.
    if isinstance(hashed_password, str):
        hashed_password = hashed_password.encode('utf-8')
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password)

def insert_user(user_id, user_name, hashed_password, email, verification_code):
    """사용자 정보와 인증 코드를 DB에 저장합니다."""
    sql = """
        INSERT INTO users (user_id, user_name, password, email, verification_code, is_verified)
        VALUES (%s, %s, %s, %s, %s, FALSE)
    """
    execute(sql, (user_id, user_name, hashed_password, email, verification_code))
    return True

def find_user_by_email(email):
    """이메일로 사용자를 찾습니다."""
    sql = "SELECT * FROM users WHERE email = %s"
    return fetchone(sql, (email,))

def set_user_verified(email):
    """사용자의 is_verified 상태를 TRUE로 변경하고 인증 코드를 삭제합니다."""
    sql = "UPDATE users SET is_verified = TRUE, verification_code = NULL WHERE email = %s"
    execute(sql, (email,))
    return True