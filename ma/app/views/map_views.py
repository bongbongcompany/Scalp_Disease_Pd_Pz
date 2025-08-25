import os
import pandas as pd
from flask import Blueprint, render_template, jsonify

import json

bp = Blueprint('map', __name__, url_prefix='/map')

# map_views.py 위치
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# views와 같은 레벨의 data_file 접근
csv_path = os.path.join(BASE_DIR, '..', '..', 'data_file', 'seoul_places.csv')
places_df = pd.read_csv(csv_path)
places_df = places_df.fillna('')  # 결측치 처리

@bp.route('/')
def show_map():
    places = places_df.to_dict(orient='records')
    json_places = json.dumps(places, ensure_ascii=False)
    return render_template('pages/map.html', places=json_places)

@bp.route('/api/places/')
def get_places():
    return jsonify(places_df.to_dict(orient='records'))

