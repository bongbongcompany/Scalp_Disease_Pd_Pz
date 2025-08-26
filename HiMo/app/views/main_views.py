# app/views/main_views.py
import csv 
import os 
from flask import Blueprint, render_template, current_app

# 'main'이라는 이름의 블루프린트 객체를 생성합니다.
bp = Blueprint('main', __name__, url_prefix='/')

def load_products():
    products = {}
    # CSV 파일 경로
    csv_path = os.path.join(current_app.root_path, 'data', 'products.csv')

    with open(csv_path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            pname = row["제품명"]  # CSV 헤더 이름에 맞게 수정하세요
            try:
                price = int(row["가격(대략)"].replace("약 ₩", "").replace(",", ""))
            except:
                price = 0

            products[pname] = {
                "problem": row["질환"],  # "문제증상" 대신 "질환"으로 맞춤
                "ingredients": row["주요 성분"],
                "price": price,
                "url": row["링크"],
                "image_url": None  # 이미지 URL 없으면 None, 필요하면 나중에 추가 가능
            }
    return products


# --- 최상위 페이지 ---
@bp.route('/')
def index():
    # templates/index.html 파일을 보여줍니다.
    return render_template('index.html')

# --- pages 폴더 내의 페이지들 ---
@bp.route('/chatbot/')
def chatbot():
    return render_template('pages/chatbot.html')

@bp.route('/diagnosis/')
def diagnosis():
    return render_template('pages/diagnosis.html')

@bp.route('/map/')
def care_map():
    return render_template('pages/map.html')

@bp.route('/model-intro/')
def model_intro():
    return render_template('pages/model_intro.html')

@bp.route('/shopping/')
def shopping():
    products = load_products()
    return render_template('pages/shopping.html', products=products)

@bp.route('/login/')
def login():
    return render_template('pages/login.html')

@bp.route('/signin/')
def signin():
    return render_template('pages/signin.html')

# --- pages/diseases 폴더 ---
@bp.route('/disease/baldness/')
def baldness():
    return render_template('pages/diseases/baldness.html')

@bp.route('/disease/dandruff/')
def disease_dandruff():
    return render_template('pages/diseases/dandruff.html')

@bp.route('/disease/erythema/')
def disease_erythema():
    return render_template('pages/diseases/erythema.html')

@bp.route('/disease/pustules/')
def disease_pustules():
    return render_template('pages/diseases/pustules.html')

@bp.route('/disease/scaling/')
def disease_scaling():
    return render_template('pages/diseases/scaling.html')

@bp.route('/disease/sebum/')
def disease_sebum():
    return render_template('pages/diseases/sebum.html')