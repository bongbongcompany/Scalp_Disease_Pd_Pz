# app/__init__.py

from flask import Flask
from flask_mail import Mail

mail = Mail() # mail 객체 생성

def create_app():
    app = Flask(__name__, static_folder='static')
    app.config['MAIL_SERVER'] = 'smtp.gmail.com'
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USERNAME'] = 'himo20250@gmail.com'
    app.config['MAIL_PASSWORD'] = 'xpmg orfp lqdm bguj'

    app.config['SECRET_KEY'] = 'human-da-6'

    # mail 객체를 app과 연결
    mail.init_app(app)

    # 블루프린트 등록
    from .views import main_views
    app.register_blueprint(main_views.bp)

    return app