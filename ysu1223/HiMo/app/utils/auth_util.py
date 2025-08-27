import bcrypt
from ..db.db_util import fetchone, execute # 너의 DB 유틸 파일 경로

def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

def check_password(password, hashed_password):
    if isinstance(hashed_password, str):
        hashed_password = hashed_password.encode('utf-8')
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password)

def insert_user(user_id, user_name, hashed_password, email, verification_code):
    """사용자 정보를 '미인증' 상태로 DB에 저장합니다."""
    sql = """
        INSERT INTO users (user_id, user_name, password, email, verification_code, is_verified)
        VALUES (%s, %s, %s, %s, %s, FALSE)
    """
    execute(sql, (user_id, user_name, hashed_password, email, verification_code))
    return True

def find_user_by_email(email):
    sql = "SELECT * FROM users WHERE email = %s"
    return fetchone(sql, (email,))

def find_user_by_id(user_id):
    sql = "SELECT * FROM users WHERE user_id = %s"
    return fetchone(sql, (user_id,))

def set_user_verified(email):
    """사용자의 is_verified 상태를 TRUE로 변경합니다."""
    sql = "UPDATE users SET is_verified = TRUE, verification_code = NULL WHERE email = %s"
    execute(sql, (email,))
    return True