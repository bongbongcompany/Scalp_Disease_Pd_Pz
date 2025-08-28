from flask import Flask
from flask_login import current_user
from flask_mail import Mail
import os

# mail 객체를 여기서 생성
mail = Mail()

def create_app():
    # 1. Flask 앱 생성
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'secret_key_dev'

    app.config.update(
        MAIL_SERVER='smtp.gmail.com',
        MAIL_PORT=465,
        MAIL_USE_SSL=True,
        MAIL_USERNAME='kus06089@gmail.com', 
        MAIL_PASSWORD='cgmcyucvhmncvabu'     
    )

    mail.init_app(app)

    @app.context_processor
    def inject_user():
        return dict(current_user=current_user)

    # 🔁 순환 임포트 방지: mail 초기화 후에 뷰를 임포트/등록
    from .views import main_views
    app.register_blueprint(main_views.bp)

    # 5. 완성된 앱을 반환
    return app