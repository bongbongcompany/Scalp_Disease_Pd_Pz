# app/views/main_views.py

from flask import Blueprint, render_template

bp = Blueprint('main', __name__, url_prefix='/')

# index.html은 경로 수정 필요 없음
@bp.route('/')
def index():
    return render_template('index.html')

# --- ▼▼▼ 이 함수들의 경로를 수정합니다 ▼▼▼ ---

@bp.route('/model/')
def model_intro():
    # 'ai_jd.html' -> 'pages/ai_jd.html'
    return render_template('pages/ai_jd.html')

@bp.route('/diagnosis/')
def ai_diagnosis():
    # 'ai_jd.html' -> 'pages/ai_jd.html'
    return render_template('pages/ai_jd.html')

@bp.route('/chatbot/')
def ai_chatbot():
    # 'generic.html' -> 'pages/generic.html'
    return render_template('pages/generic.html')

@bp.route('/products/')
def products():
    # 'elements.html' -> 'pages/elements.html'
    return render_template('pages/elements.html')

@bp.route('/baldness/')
def baldness():
    # 'baldness.html' -> 'pages/baldness.html'
    return render_template('pages/baldness.html')

@bp.route('/map/')
def care_map():
    # 'map.html' -> 'pages/map.html'
    return render_template('pages/map.html')