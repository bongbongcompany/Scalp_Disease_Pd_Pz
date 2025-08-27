import pymysql

loginData = {
    'host': '192.168.0.36',
    'user': 'himo',
    'passwd': '235700',
    'database': 'himo_db',
}

def get_connection():
    return pymysql.connect(
        host=loginData['host'],
        user=loginData['user'],
        password=loginData['passwd'],
        db=loginData['database'],
        charset='utf8mb4',
        cursorclass=pymysql.cursors.Cursor,
        autocommit=True
    )

def validate_signup_form(form: dict) -> dict:
    errors = {}
    user_id = (form.get('user_id') or '').strip()
    user_pwd = form.get('user_pwd') or ''
    user_pwd_confirm = form.get('user_pwd_confirm') or ''
    user_email = (form.get('user_email') or '').strip()

    if not user_id:
        errors['user_id'] = '아이디는 필수입니다.'
    if not user_pwd:
        errors['user_pwd'] = '비밀번호는 필수입니다.'
    elif user_pwd != user_pwd_confirm:
        errors['user_pwd_confirm'] = '비밀번호가 일치하지 않습니다.'
    if not user_email:
        errors['user_email'] = '이메일은 필수입니다.'

    return errors

def create_user(user_id: str, user_pwd: str, user_email: str) -> bool:
    """회원가입 시도 → 성공(True), 실패(False)"""
    sql = "INSERT INTO users (id, passwd, email) VALUES (%s, %s, %s)"
    try:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(sql, (user_id, user_pwd, user_email))
        return True
    except pymysql.err.IntegrityError:
        # 보통 중복 아이디/이메일 등 유니크 제약 위반
        return False
    except Exception as e:
        # 기타 DB 에러
        print("DB Error:", e)  # 개발 중 로그
        return False
