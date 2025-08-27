from flask import Flask
from flask_mail import Mail
import os

# mail 객체를 여기서 생성
mail = Mail()

def create_app():
    # 1. Flask 앱 생성
    app = Flask(__name__)

    # 세션을 위한 시크릿 키 설정
    app.secret_key = os.urandom(32)

    app.config['DB_HOST'] = 'localhost'          # 데이터베이스 서버 주소 (보통 localhost)
    app.config['DB_USER'] = 'root'     # 너의 MySQL 사용자 이름
    app.config['DB_PASSWORD'] = 'wndns123.'   # 너의 MySQL 비밀번호
    app.config['DB_NAME'] = 'himo_db'            # 사용할 데이터베이스 이름
    
    # 2. 이메일 설정 (비밀번호 등은 .env 파일로 관리하는 것이 더 안전해)
    app.config.update(
        MAIL_SERVER='smtp.gmail.com',
        MAIL_PORT=465,
        MAIL_USE_SSL=True,
        MAIL_USERNAME='kus06089@gmail.com', # 너의 Gmail 주소
        MAIL_PASSWORD='cgmcyucvhmncvabu'      # 너의 Gmail 앱 비밀번호
    )
    
    # 3. mail 객체를 앱과 함께 초기화
    mail.init_app(app)

    # 4. 우리가 만든 main_views.py의 블루프린트(bp)를 앱에 등록
    from .views import main_views
    app.register_blueprint(main_views.bp)

    # 5. 완성된 앱을 반환
    return app