import bcrypt
# 같은 폴더에 있는 db_util.py 파일에서 필요한 함수들을 가져옵니다.
from .db_util import fetchone, execute, get_connection # <--- 이 부분을 수정!
from flask_login import UserMixin
import re

def hash_password(password):
    """비밀번호를 해싱합니다."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

def check_password(password, hashed_password):
    """비밀번호가 일치하는지 확인합니다."""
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

def create_user(form):
    """폼 데이터로 새 사용자를 생성하고 성공 여부를 반환합니다."""
    user_id = form.get('user_id')
    user_pwd = form.get('user_pwd')
    user_email = form.get('user_email')

    # 모든 필드가 있는지 다시 한번 확인
    if not all([user_id, user_pwd, user_email]):
        return False

    # 비밀번호 해싱
    hashed_password = hash_password(user_pwd)

    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                # users 테이블에 새로운 사용자 정보를 삽입
                sql = """
                    INSERT INTO users (user_id, user_pwd, email) 
                    VALUES (%s, %s, %s) 
                """
                # user_id가 이미 존재하면 DB 제약 조건에 의해 예외가 발생함
                cursor.execute(sql, (user_id, hashed_password, user_email))
            conn.commit()
        return True  # 성공적으로 추가되면 True 반환
    except Exception as e:
        # DB 오류 (예: user_id 중복) 발생 시
        print(f"Error in create_user: {e}")
        return False # 실패 시 False 반환

def find_user_by_email(email):
    """이메일로 사용자를 찾습니다."""
    sql = "SELECT * FROM users WHERE email = %s"
    return fetchone(sql, (email,))

def set_user_verified(email):
    """사용자의 is_verified 상태를 TRUE로 변경하고 인증 코드를 삭제합니다."""
    sql = "UPDATE users SET is_verified = TRUE, verification_code = NULL WHERE email = %s"
    execute(sql, (email,))
    return True

class User(UserMixin):
    def __init__(self, user_id, email):
        self.id = user_id  # Flask-Login에서 사용되는 고유 ID
        self.email = email

def load_user(user_id):
    """Flask-Login이 세션에서 사용자 ID를 통해 사용자 객체를 로드하는 함수"""
    sql = "SELECT * FROM users WHERE user_id = %s"
    user_data = fetchone(sql, (user_id,))
    if user_data:
        return User(user_data['user_id'], user_data['email'])
    return None