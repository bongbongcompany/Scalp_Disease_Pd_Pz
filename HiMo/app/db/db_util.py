import pymysql
from pymysql.cursors import DictCursor

# DB 접속 정보 (여기서 한 번만 설정하면 됨)
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'database': 'demoweb2',       # 사용할 데이터베이스 이름
    'user': 'demoweb2_user',     # DB 사용자 이름
    'password': 'demoweb2_user', # DB 비밀번호
    'cursorclass': DictCursor    # 결과를 딕셔너리로 받기
}

def execute(sql, params=None):
    """ INSERT, UPDATE, DELETE 쿼리 실행용 함수 """
    conn = None
    cursor = None
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
    except Exception as e:
        print("DB Execute Error:", e)
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def fetchone(sql, params=None):
    """ SELECT 쿼리 (한 건) 실행용 함수 """
    conn = None
    cursor = None
    result = None
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute(sql, params)
        result = cursor.fetchone()
    except Exception as e:
        print("DB Fetch Error:", e)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    return result

# fetchall 함수도 필요하다면 추가할 수 있음