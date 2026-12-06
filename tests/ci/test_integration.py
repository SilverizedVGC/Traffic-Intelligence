import io
import json
import runpy
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest
import predictor
import server


def request(base_url, path):
    try:
        response = urlopen(base_url + path, timeout=10)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.headers, response.read()


@pytest.mark.parametrize('garage', ['north-garage', 'south-garage', 'west-garage', 'south-campus-garage'])
def test_prediction_api(base_url, garage):
    status, headers, body = request(base_url, f'/api/predictions?garageId={garage}&time=1200')
    assert status == 200
    assert headers.get_content_type() == 'application/json'
    data = json.loads(body)
    assert data['garageId'] == garage
    assert data['inputTime'] == '12:00'
    assert data['isMock'] == (garage != 'north-garage')
    assert [p['targetColumn'] for p in data['predictions']] == [str(i) for i in range(201, 206)]
    assert all(0 <= p['occupancyPercent'] <= 100 for p in data['predictions'])


@pytest.mark.parametrize('query', ['garageId=unknown', 'time=noon', 'time=655', 'time=1203', 'time=2160'])
def test_api_invalid_input(base_url, query):
    status, _, body = request(base_url, '/api/predictions?' + query)
    assert status == 400
    assert json.loads(body)['error']


def test_default_prediction(base_url):
    status, _, body = request(base_url, '/api/predictions')
    assert status == 200
    data = json.loads(body)
    assert data['garageId'] == 'north-garage'
    assert len(data['predictions']) == 5


def test_underscore_garage_id(base_url):
    status, _, body = request(base_url, '/api/predictions?garageId=south_garage&time=1200')
    assert status == 200
    assert json.loads(body)['garageId'] == 'south-garage'


def test_missing_model_data(base_url, tmp_path, monkeypatch):
    monkeypatch.setattr(predictor, 'YOLO_MODEL_OUTPUT_PATH', tmp_path / 'missing.txt')
    status, _, body = request(base_url, '/api/predictions?time=1200')
    assert status == 503
    assert 'Missing prediction file' in json.loads(body)['error']


def test_feed_proxy_success(base_url, monkeypatch):
    feed = b'<html>Sample garage feed</html>'
    monkeypatch.setattr(server, 'urlopen', lambda *args, **kwargs: io.BytesIO(feed))
    status, headers, body = request(base_url, '/api/parking')
    assert status == 200
    assert headers.get_content_type() == 'text/html'
    assert body == feed


def test_feed_proxy_failure(base_url, offline_feed):
    status, _, _ = request(base_url, '/api/parking')
    assert status == 502


def test_static_parking_page(base_url):
    status, _, body = request(base_url, '/parking.html')
    assert status == 200
    assert b'id="parking-grid"' in body
    assert b'parking.js' in body


def test_merge_to_north_prediction(base_url, tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[2] / 'src' / 'Spots taken test' / 'merge.py'
    (tmp_path / 'resultsIn.txt').write_text('Total unique detections: 30\n')
    (tmp_path / 'resultsOut.txt').write_text('Total unique detections: 12\n')
    monkeypatch.chdir(tmp_path)
    runpy.run_path(str(script), run_name='__main__')
    output = tmp_path / 'spaces_occupied.txt'
    assert output.read_text() == '18'
    monkeypatch.setattr(predictor, 'YOLO_MODEL_OUTPUT_PATH', output)
    status, _, body = request(base_url, '/api/predictions?time=1200')
    assert status == 200
    expected = predictor.predict_occupancy(1200)
    assert [p['occupancyPercent'] for p in json.loads(body)['predictions']] == [round(n, 1) for n in expected]
