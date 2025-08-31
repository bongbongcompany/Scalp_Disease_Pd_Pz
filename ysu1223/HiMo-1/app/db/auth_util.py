import bcrypt
import re
from .db_util import get_connection # 👈 1단계: import 수정

def hash_password(password):
    """비밀번호를 해싱합니다."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def check_password(password, hashed_password):
    """비밀번호가 맞는지 확인합니다."""
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

def get_user_info(user_id):
    """사용자 ID로 사용자 정보를 가져옵니다."""
    # 👇 2단계: 'with get_connection()...' 구문으로 올바르게 DB 사용
    with get_connection() as conn:
        with conn.cursor() as cursor:
            sql = "SELECT * FROM users WHERE user_id = %s"
            cursor.execute(sql, (user_id,))
            user = cursor.fetchone()
    return user

def validate_form(form):
    """회원가입 폼 유효성을 검사합니다."""
    errors = {}
    user_id = form.get('user_id', '').strip()
    user_pwd = form.get('user_pwd', '')
    user_pwd_confirm = form.get('user_pwd_confirm', '')
    user_email = form.get('user_email', '').strip()

    if not user_id: errors['user_id'] = '아이디를 입력하세요.'
    if not user_pwd: errors['user_pwd'] = '비밀번호를 입력하세요.'
    if user_pwd != user_pwd_confirm: errors['user_pwd_confirm'] = '비밀번호가 일치하지 않습니다.'
    if not re.match(r"[^@]+@[^@]+\.[^@]+", user_email): errors['user_email'] = '유효한 이메일 주소를 입력하세요.'
    
    return errors

def check_id(user_id):
    """사용자 ID가 이미 존재하는지 확인합니다."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            sql = "SELECT user_id FROM users WHERE user_id = %s"
            cursor.execute(sql, (user_id,))
            result = cursor.fetchone()
    return result is not None

def create_user(form):
    """폼 데이터로 새 사용자를 생성합니다."""
    user_id = form.get('user_id')
    user_pwd = form.get('user_pwd')
    user_email = form.get('user_email')
    hashed_password = hash_password(user_pwd)
    
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                sql = "INSERT INTO users (user_id, user_pwd, email) VALUES (%s, %s, %s)"
                cursor.execute(sql, (user_id, hashed_password, user_email))
            conn.commit()
        return True
    except Exception as e:
        print(f"Error in create_user: {e}")
        return False

def update_user_password(user_id, new_password):
    """사용자의 비밀번호를 업데이트합니다."""
    hashed_password = hash_password(new_password)
    with get_connection() as conn:
        with conn.cursor() as cursor:
            sql = "UPDATE users SET user_pwd = %s WHERE user_id = %s"
            cursor.execute(sql, (hashed_password, user_id))
        conn.commit()

def delete_user(user_id):
    """사용자를 삭제합니다."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            # 찜 목록 등 다른 테이블의 관련 데이터도 함께 삭제해야 할 수 있음
            sql_fav = "DELETE FROM favorites WHERE user_id = %s"
            cursor.execute(sql_fav, (user_id,))
            sql_user = "DELETE FROM users WHERE user_id = %s"
            cursor.execute(sql_user, (user_id,))
        conn.commit()

def get_favorite(user_id):
    """사용자의 찜 목록을 가져옵니다."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            sql = "SELECT product_name FROM favorites WHERE user_id = %s"
            cursor.execute(sql, (user_id,))
            # fetchall()은 결과를 튜플의 리스트로 반환 -> (('제품1',), ('제품2',))
            # 리스트 컴프리헨션을 사용해 이름만 추출 -> ['제품1', '제품2']
            favorites = [item['product_name'] for item in cursor.fetchall()]
    return favorites

def set_favorite(user_id, product_name):
    """사용자의 찜 목록을 추가/삭제합니다."""
    status = ''
    with get_connection() as conn:
        with conn.cursor() as cursor:
            sql_check = "SELECT * FROM favorites WHERE user_id = %s AND product_name = %s"
            cursor.execute(sql_check, (user_id, product_name))
            is_exist = cursor.fetchone()
            
            if is_exist:
                sql_delete = "DELETE FROM favorites WHERE user_id = %s AND product_name = %s"
                cursor.execute(sql_delete, (user_id, product_name))
                status = 'removed'
            else:
                sql_insert = "INSERT INTO favorites (user_id, product_name) VALUES (%s, %s)"
                cursor.execute(sql_insert, (user_id, product_name))
                status = 'added'
        conn.commit()
    return status

def get_all_products():
    """모든 상품 정보를 가져옵니다."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            sql = "SELECT * FROM products"
            cursor.execute(sql)
            products = cursor.fetchall()
    return products