from functools import lru_cache
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as functional

# South uses mock training data and has no dedicated live vehicle count yet.
# Do not read North Garage's spaces_occupied.txt for South forecasts.

class ParkingPredictor(nn.Module):
    def __init__(self):
        super().__init__()
        self.n1 = nn.Linear(1, 16)
        self.n2 = nn.Linear(16, 16)
        self.out = nn.Linear(16, 5)

    def forward(self, values):
        values = functional.relu(self.n1(values))
        values = functional.relu(self.n2(values))
        return self.out(values)


@lru_cache(maxsize=1)
def load_model():
    model = ParkingPredictor()
    weights_path = Path(__file__).resolve().with_name("south_garage_weights.pth")
    weights = torch.load(weights_path, map_location="cpu", weights_only=True)
    model.load_state_dict(weights)
    model.eval()
    return model


def predict_occupancy(time_value):
    if (
        isinstance(time_value, bool)
        or not isinstance(time_value, (int, float))
        or int(time_value) != time_value
    ):
        raise ValueError("Prediction time must be a valid HHMM value.")

    time_value = int(time_value)
    hour, minute = divmod(time_value, 100)
    if not (7 <= hour <= 21 and 0 <= minute < 60 and minute % 5 == 0):
        raise ValueError("Prediction time must be between 0700 and 2100 in 5-minute increments.")

    model_input = torch.tensor([[float(time_value)]], dtype=torch.float32)

    with torch.no_grad():
        model_predictions = load_model()(model_input).squeeze(0).tolist()

    return [max(0.0, min(100.0, prediction)) for prediction in model_predictions]
