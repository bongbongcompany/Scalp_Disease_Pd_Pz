# app/__init__.py

from flask import Flask

def create_app():
    # Flask 앱 객체를 생성합니다.
    app = Flask(__name__)

    # 위에서 만든 main_views.py 파일의 블루프린트(bp)를 앱에 등록합니다.
    from .views import main_views, map_views
    app.register_blueprint(main_views.bp)
    app.register_blueprint(map_views.bp)
    
    return app