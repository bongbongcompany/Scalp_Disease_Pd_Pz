<<<<<<< HEAD
# app/__init__.py

from flask import Flask
=======
from flask import Flask
from flask_login import current_user

>>>>>>> 305b92804c1b0d98ab12a6a3899ea6bd603ab1b6
from flask_mail import Mail

mail = Mail()

def create_app():
    # Flask 앱 객체를 생성합니다.
    app = Flask(__name__)
<<<<<<< HEAD

=======
    
>>>>>>> 305b92804c1b0d98ab12a6a3899ea6bd603ab1b6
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

    return app