import pymysql

def insert_member(member):
    cursor = None   # 명령 처리기
    conn = None     # 연결 객체
    try:
        # 1. 연결
        conn = pymysql.connect(host='localhost',
                               port=3306,
                               database='demoweb2',
                               user='demoweb2_user',
                               password='demoweb2_user')
        
        # 2. 명령 객체 만들기
        cursor = conn.cursor()
        
        # 3. 명령 실행 (SQL)
        sql = "insert into member (memberid, passwd, email) values (%s, %s, %s)"
        cursor.execute(sql, member) # 한 건의 데이터 처리 (여러 건 처리는 executemany 사용)
        conn.commit() # 수정 내용을 원본 테이블에 일괄 적용

        # 4. 결과 처리 (SELECT 인 경우)
        
    except Exception as e:
        print('회원 정보 데이터 저장 실패 : ', e)
        if conn:
            conn.rollback() # 수정 내용을 일괄 취소
    finally:
        # 5. 연결 종료
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def select_member_by_id(member_id):
    row = None
    cursor = None
    conn = None
    try:
        conn = pymysql.connect(host='localhost',
                               port=3306,
                               database='demoweb2',
                               user='demoweb2_user',
                               password='demoweb2_user')
        
        cursor = conn.cursor()

        sql = """select memberid, passwd, email, usertype, regdate, active
                 from member 
                 where memberid = %s"""
        
        cursor.execute(sql, [member_id])

        row = cursor.fetchone() # 조회 결과 중 첫 번째 행만 가져오기 ( 모두 가져오기는 fetchall )

    except Exception as e:
        print('데이터 조회 실패', e)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return row