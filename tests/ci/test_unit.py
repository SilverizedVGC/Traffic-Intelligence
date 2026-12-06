import pytest
import torch
import predictor
import predictor_south
import run_pipeline
import server


@pytest.mark.parametrize('module', [predictor, predictor_south])
@pytest.mark.parametrize('time_value', [True, '1200', 1200.5, 655, 1260, 1203])
def test_invalid_prediction_time(module, time_value):
    with pytest.raises(ValueError):
        module.predict_occupancy(time_value)


@pytest.mark.parametrize('text,expected', [(' 125\n', 125), ('invalid', None), (None, None)])
def test_read_occupancy(tmp_path, monkeypatch, text, expected):
    path = tmp_path / 'spaces_occupied.txt'
    monkeypatch.setattr(predictor, 'YOLO_MODEL_OUTPUT_PATH', path)
    if text is None:
        with pytest.raises(FileNotFoundError):
            predictor.get_yolo_output()
    else:
        path.write_text(text)
        if expected is None:
            with pytest.raises(ValueError):
                predictor.get_yolo_output()
        else:
            assert predictor.get_yolo_output() == expected


@pytest.mark.parametrize('count', [-1, 1446])
def test_out_of_range_occupancy(monkeypatch, count):
    monkeypatch.setattr(predictor, 'get_yolo_output', lambda: count)
    with pytest.raises(ValueError):
        predictor.predict_occupancy(1200)


def test_north_blends_live_and_model(monkeypatch):
    monkeypatch.setattr(predictor, 'get_yolo_output', lambda: 1445)
    monkeypatch.setattr(predictor, 'load_model', lambda: lambda x: torch.tensor([[0., 50., 100., 200., -1000.]]))
    assert predictor.predict_occupancy(1200) == pytest.approx([90, 95, 100, 100, 0])


def test_south_clamps_predictions(monkeypatch):
    monkeypatch.setattr(predictor_south, 'load_model', lambda: lambda x: torch.tensor([[-5., 25., 50., 75., 105.]]))
    assert predictor_south.predict_occupancy(1200) == [0, 25, 50, 75, 100]


@pytest.mark.parametrize('garage,scale', [('west-garage', .9), ('south-campus-garage', .35)])
def test_mock_garage_scaling(tmp_path, monkeypatch, garage, scale):
    (tmp_path / 'parkingdata_south_mock.csv').write_text('200,201,202,203,204,205\n700,10,20,30,40,50\n')
    monkeypatch.setattr(server, 'PREDICTION_DIRECTORY', tmp_path)
    assert server.mock_predictions(garage, 700) == pytest.approx([n * scale for n in [10, 20, 30, 40, 50]])


def test_missing_mock_time():
    with pytest.raises(ValueError):
        server.mock_predictions('west-garage', 100)


@pytest.mark.parametrize('seconds,expected', [(0, '00:00:00'), (65, '00:01:05'), (3661, '01:01:01')])
def test_elapsed_format(seconds, expected):
    assert run_pipeline.format_elapsed(seconds) == expected
