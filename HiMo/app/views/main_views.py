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


# --- CSV 데이터 로딩 로직 (오류 해결) ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, '..', '..', 'data_file', 'seoul_places.csv')
places_df = None # 앱 시작 시에는 읽지 않음

def load_places_data():
    """CSV 파일을 필요할 때만 읽어오는 함수"""
    global places_df
    if places_df is None:
        try:
            places_df = pd.read_csv(CSV_PATH)
            places_df = places_df.fillna('')
            print(f"성공: {CSV_PATH} 에서 데이터를 불러왔습니다.")
        except FileNotFoundError:
            print(f"오류: {CSV_PATH} 에서 파일을 찾을 수 없습니다.")
            places_df = pd.DataFrame()
    return places_df

# --- 라우트 함수들 ---

@bp.route('/')
def index():
    return render_template('index.html')

# --- pages 폴더 내의 페이지들 ---
@bp.route('/chatbot/')
def chatbot():
    return render_template('pages/chatbot.html')

@bp.route("/diagnosis/", methods=["GET", "POST"])
def diagnosis():
    models = load_models()
    if request.method == "POST":
        x_img, preview_uri = encode_img(request.files.get("image"))
        x_meta = encode_meta(request.form)
        results = predicts(models, x_img, x_meta)
        return render_template("pages/diagnosis.html", results=results, image_url=preview_uri)
    return render_template("pages/diagnosis.html", results=None)

@bp.route('/map/')
def care_map():
    df = load_places_data() # 필요할 때 데이터 로드
    places = df.to_dict(orient='records')
    return render_template('pages/map.html', places=places)

@bp.route('/api/places/')
def get_places():
    df = load_places_data() # 필요할 때 데이터 로드
    return jsonify(df.to_dict(orient='records'))

@bp.route('/model-intro/')
def model_intro():
    return render_template('pages/model_intro.html')

@bp.route('/shopping/')
def shopping():
    products = load_products()
    return render_template('pages/shopping.html', products=products)

# --- ▼▼▼▼▼ 로그인 및 회원가입 기능 통합 ▼▼▼▼▼ ---

# 로그인 페이지
@bp.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # --- 여기에 실제 로그인 처리 로직 추가 ---
        user_id = request.form.get('user_id')
        password = request.form.get('password')
        #     ... (DB에서 사용자 정보 확인 및 세션 처리) ...
        return redirect(url_for('main.index')) # 로그인 성공 시 메인 페이지로
    return render_template('pages/login.html')

# 회원가입 페이지
@bp.route('/signin/', methods=['GET', 'POST'])
def signin():
    if request.method == 'POST':
        user_id = request.form['user_id']
        user_name = request.form['user_name']
        password = request.form['password']
        email = request.form['email']
        
        if auth_util.find_user_by_email(email):
            return "이미 가입된 이메일입니다."

        hashed_password = auth_util.hash_password(password)
        verification_code = email_util.generate_code()
        
        email_util.send_verification_email(email, verification_code)
        
        auth_util.insert_user(user_id, user_name, hashed_password, email, verification_code)
        
        # 인증 코드 입력 페이지로 이동
        return redirect(url_for('main.verify_email', email=email))
    
    # GET 요청일 때는 회원가입 폼을 보여줌
    return render_template('signin.html')

# 이메일 인증 페이지
@bp.route('/verify/', methods=['GET', 'POST'])
def verify_email():
    if request.method == 'POST':
        email = request.form['email']
        code = request.form['code']
        
        user = auth_util.find_user_by_email(email)
        
        if user and user['verification_code'] == code:
            auth_util.set_user_verified(email)
            # 인증 성공 시 로그인 페이지로 이동
            return redirect(url_for('main.login'))
        else:
            return "인증 코드가 올바르지 않습니다."

    email = request.args.get('email')
    return render_template('auth/verify.html', email=email)

# --- ▲▲▲▲▲ 여기까지 통합 ▲▲▲▲▲ ---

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