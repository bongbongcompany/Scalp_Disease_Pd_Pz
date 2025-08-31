import pymysql
from flask import g, current_app

loginData = {
    'host': '127.0.0.1',
    'port': 3306,
    'user': 'root',
    'password': 'wndns123.', # 여기에 네 실제 비밀번호를 입력해
    'db': 'HiMo_db2', # 여기에 네 실제 데이터베이스 이름을 입력해
    'charset': 'utf8',
    'cursorclass': pymysql.cursors.DictCursor # 결과를 딕셔너리 형태로 받기 위한 설정
}

def get_connection():
    """데이터베이스 연결 객체를 반환하는 함수"""
    conn = pymysql.connect(**loginData)
    return conn