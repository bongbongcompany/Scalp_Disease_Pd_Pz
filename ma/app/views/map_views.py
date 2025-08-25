import pandas as pd
from flask import Blueprint, render_template, jsonify

bp = Blueprint('map', __name__, url_prefix='/map')

# CSV 데이터 로드
places_df = pd.read_csv('data_file/seoul_places.csv')

@bp.route('/')
def show_map():
    places = places_df.to_dict(orient='records')
    return render_template('pages/map.html', places=places)

@bp.route('/api/places/')
def get_places():
    return jsonify(places_df.to_dict(orient='records'))
