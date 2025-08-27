import pymysql
from flask import g, current_app

def get_db():
    if 'db' not in g:
        g.db = pymysql.connect(
            host=current_app.config['DB_HOST'],
            user=current_app.config['DB_USER'],
            password=current_app.config['DB_PASSWORD'],
            db=current_app.config['DB_NAME'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
    return g.db

def fetchone(sql, args=None):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(sql, args)
    result = cursor.fetchone()
    cursor.close()
    return result

def fetchall(sql, args=None):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(sql, args)
    result = cursor.fetchall()
    cursor.close()
    return result

def execute(sql, args=None):
    db = get_db()
    cursor = db.cursor()
    cursor.execute(sql, args)
    db.commit()
    cursor.close()