# app/views/main_views.py

from flask import Blueprint, render_template

bp = Blueprint('main', __name__, url_prefix='/')

# 기본 홈페이지
@bp.route('/')
def index():
    return render_template('index.html')

# --- ▼▼▼ base.html의 사이드바 링크에 필요한 함수들 ▼▼▼ ---

# '모델 소개' 페이지
@bp.route('/model/')
def model_intro():
    # templates/ai_jd.html 파일을 보여줍니다.
    return render_template('ai_jd.html')

# 'AI 두피 정밀 진단' 페이지
@bp.route('/diagnosis/')
def ai_diagnosis():
    # templates/ai_jd.html 파일을 보여줍니다. (임시로 같은 파일 연결)
    return render_template('ai_jd.html')

# 'AI 챗봇 솔루션' 페이지
@bp.route('/chatbot/')
def ai_chatbot():
    # templates/generic.html 파일을 보여줍니다.
    return render_template('generic.html')

# '추천 제품' 페이지
@bp.route('/products/')
def products():
    # templates/elements.html 파일을 보여줍니다.
    return render_template('elements.html')

# '탈모' 페이지
@bp.route('/baldness/')
def baldness():
    # templates/baldness.html 파일을 보여줍니다.
    return render_template('baldness.html')

# '전문 케어맵' 페이지
@bp.route('/map/')
def care_map():
    # templates/map.html 파일을 보여줍니다.
    return render_template('map.html')