from flask import Flask
from flask_mail import Mail
from flask_login import LoginManager, UserMixin
from .db import auth_util

# Flask-Mail 객체 생성
mail = Mail()
# Flask-Login 객체 생성
login_manager = LoginManager()

class User(UserMixin):
    def __init__(self, user_id):
        self.id = user_id

@login_manager.user_loader
def load_user(user_id):
    user_info = auth_util.get_user_info(user_id)
    if user_info:
        return User(user_id=user_info['user_id'])
    return None

def create_app():
    app = Flask(__name__, static_folder='static')
    
    # 비밀 키 설정
    app.config['SECRET_KEY'] = 'human-da-6'
    app.config['MAIL_SERVER'] = 'smtp.gmail.com'
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USERNAME'] = 'himo20250@gmail.com' # 실제 이메일
    app.config['MAIL_PASSWORD'] = 'xpmg orfp lqdm bguj' # 실제 앱 비밀번호
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USE_SSL'] = False
    
    # Mail 객체 초기화
    mail.init_app(app)

    # LoginManager 객체 초기화
    login_manager.init_app(app)
    # 로그인이 필요한 페이지 접근 시 리다이렉트할 경로 설정
    login_manager.login_view = 'main.login' 

    # 블루프린트 등록
    from .views import main_views
    app.register_blueprint(main_views.bp)

    return app