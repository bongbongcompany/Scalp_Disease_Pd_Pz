from flask import Flask
<<<<<<< HEAD
from flask_login import LoginManager,current_user

from .views import main_views
from app.db.auth_util import load_user
=======
from flask_mail import Mail
>>>>>>> 5988a7a77300ad51fb5bc7820bcb6a6d089f10fb

mail = Mail()

def create_app():
    app = Flask(__name__)
    app.secret_key = 'your-secret-key'  # 실제 배포 시 환경변수 등으로 관리 권장

<<<<<<< HEAD
    # 로그인 매니저 초기화
    login_manager.init_app(app)
    login_manager.login_view = 'main.login'  # 로그인 안 되어 있으면 이 페이지로 리디렉트
    
    # 사용자 로드 함수 등록
    login_manager.user_loader(load_user)

    @app.context_processor
    def inject_user():
        return dict(current_user=current_user)
    # 블루프린트 등록
=======
    app.config['SECRET_KEY'] = 'secret_key_dev'

    app.config.update(
        MAIL_SERVER='smtp.gmail.com',
        MAIL_PORT=465,
        MAIL_USE_SSL=True,
        MAIL_USERNAME='kus06089@gmail.com', 
        MAIL_PASSWORD='cgmcyucvhmncvabu'     
    )

    mail.init_app(app)

    # 🔁 순환 임포트 방지: mail 초기화 후에 뷰를 임포트/등록
    from .views import main_views
>>>>>>> 5988a7a77300ad51fb5bc7820bcb6a6d089f10fb
    app.register_blueprint(main_views.bp)


    return app
