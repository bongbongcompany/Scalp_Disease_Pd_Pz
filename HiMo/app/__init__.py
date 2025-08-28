from flask import Flask
from flask_login import LoginManager,current_user

from .views import main_views
from app.db.auth_util import load_user

login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.secret_key = 'your-secret-key'  # 실제 배포 시 환경변수 등으로 관리 권장

    # 로그인 매니저 초기화
    login_manager.init_app(app)
    login_manager.login_view = 'main.login'  # 로그인 안 되어 있으면 이 페이지로 리디렉트
    
    # 사용자 로드 함수 등록
    login_manager.user_loader(load_user)

    @app.context_processor
    def inject_user():
        return dict(current_user=current_user)
    # 블루프린트 등록
    app.register_blueprint(main_views.bp)


    return app
