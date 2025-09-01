# app/db_util.py
import pymysql
import bcrypt
import re

#loginData = {
#    'host': '192.168.0.13',
#    'port': 3306,
#    'user': 'HiMo',
#    'passwd': '1234',
#    'database': 'himo_db',
#}

loginData = {
    'host': '192.168.0.36',
    'port': 3306,
    'user': 'HiMo',
    'passwd': '1234',
    'database': 'himo_db',
}

def get_connection():
    return pymysql.connect(
        host=loginData['host'],
        port=loginData['port'],
        user=loginData['user'],
        password=loginData['passwd'],
        db=loginData['database'],
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )

def validate_form(form: dict) -> dict:
    errors = {}
    user_id = (form.get('user_id') or '').strip()
    user_pwd = form.get('user_pwd') or ''
    user_pwd_confirm = form.get('user_pwd_confirm') or ''
    user_email = (form.get('user_email') or '').strip()
    email_code = (form.get('email_code') or '').strip()

    if 'user_id' in form and not user_id:
        errors['user_id'] = '아이디는 필수입니다.'

    if 'user_pwd' in form and not user_pwd:
        errors['user_pwd'] = '비밀번호는 필수입니다.'

    if 'user_pwd_confirm' in form:
        if not user_pwd_confirm:
            errors['user_pwd_confirm'] = '비밀번호 확인은 필수입니다.'
        elif user_pwd != user_pwd_confirm:
            errors['user_pwd_confirm'] = '비밀번호가 일치하지 않습니다.'

    if 'user_email' in form:
        if not user_email:
            errors['user_email'] = '이메일은 필수입니다.'
        elif not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', user_email):
                errors['user_email'] = '올바른 이메일 형식이 아닙니다.'
                
    if 'email_code' in form:
        if not email_code:
            errors['email_code'] = '인증코드는 필수입니다.'
        elif not re.fullmatch(r'\d{6}', email_code):
            errors['email_code'] = '인증코드는 6자리 숫자여야 합니다.'
    return errors

def check_id(user_id: str) -> bool:
    sql = "SELECT 1 FROM users WHERE user_id=%s LIMIT 1"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (user_id,))
        return cur.fetchone() is not None

def check_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_user(user_id: str, user_pwd: str, user_email: str) -> bool:
    if check_id(user_id):
        return False
    hashed = bcrypt.hashpw(user_pwd.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    sql = "INSERT INTO users (user_id, user_pwd, email) VALUES (%s, %s, %s)"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (user_id, hashed, user_email))
    return True

def get_user_info(user_id: str):
    sql = "SELECT * FROM users WHERE user_id=%s LIMIT 1"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (user_id,))
        return cur.fetchone()

def update_user_password(user_id: str, new_password: str):
    """사용자의 비밀번호를 해시하여 DB에 업데이트합니다."""
    # 새로운 비밀번호를 bcrypt로 해시합니다.
    hashed = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    sql = "UPDATE users SET user_pwd=%s WHERE user_id=%s"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (hashed, user_id))

def delete_user(user_id: str):
    """사용자 ID를 기반으로 DB에서 사용자 계정을 비활성화합니다."""
    sql = "UPDATE users SET active = 0 WHERE user_id = %s"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (user_id,))
        conn.commit()

def set_user_info(user: dict):
    if "user_id" not in user:
        raise ValueError("user_id is required")

    fields = [f"{k}=%s" for k in user if k != "user_id"]
    vals = [v for k, v in user.items() if k != "user_id"]
    if not fields:
        return
    sql = f"UPDATE users SET {', '.join(fields)} WHERE user_id=%s"
    vals.append(user["user_id"])
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, vals)

def get_favorite(user_id: str):
    sql = """
        SELECT p.*
          FROM favorites f
          JOIN products p ON p.product_id = f.product_id
         WHERE f.user_id=%s
         ORDER BY p.product_id DESC
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (user_id,))
        return cur.fetchall()

def set_favorite(user_id: str, product_id: int, value: bool):
    if value:
        sql = "INSERT IGNORE INTO favorites (user_id, product_id) VALUES (%s, %s)"
    else:
        sql = "DELETE FROM favorites WHERE user_id=%s AND product_id=%s"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (user_id, product_id))
def set_favorite_and_update_likes(user_id: str, product_id: int, value: bool) -> int:
    """
    value=True  -> favorites에 추가(신규일 때만) + products.likes += 1
    value=False -> favorites에서 제거(있을 때만) + products.likes -= 1 (최소 0)
    return: +1, -1, 0 (실제 변경량)
    """
    with get_connection() as conn, conn.cursor() as cur:
        if value:
            sql = "INSERT IGNORE INTO favorites (user_id, product_id) VALUES (%s, %s)"
            cur.execute(sql, (user_id, product_id))
            delta = 1 if cur.rowcount == 1 else 0
        else:
            sql = "DELETE FROM favorites WHERE user_id=%s AND product_id=%s"
            cur.execute(sql, (user_id, product_id))
            delta = -1 if cur.rowcount == 1 else 0

        if delta != 0:
            cur.execute(
                "UPDATE products SET likes = GREATEST(likes + %s, 0) WHERE product_id = %s",
                (delta, product_id)
            )
    return delta

def get_all_products():
    sql = """
        SELECT * FROM products
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()

def get_product_id_by_name(product_name: str) -> int:
    sql = "SELECT product_id FROM products WHERE product_name = %s"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (product_name,))
        row = cur.fetchone()
        return row['product_id'] if row else None