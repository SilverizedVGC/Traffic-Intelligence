from functools import lru_cache
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as functional

# Model A output location: src/Spots taken test/spaces_occupied.txt
YOLO_MODEL_OUTPUT_PATH = (
    Path(__file__).resolve().parent.parent / "Spots taken test" / "spaces_occupied.txt"
)
PARKING_CAPACITY = 1445
LIVE_OCCUPANCY_WEIGHT = 0.9

# Note: Output is just a single number representing amount of occupied spaces.
def get_yolo_output():
    if not YOLO_MODEL_OUTPUT_PATH.exists():
        raise FileNotFoundError(
            f"YOLO model output file not found at {YOLO_MODEL_OUTPUT_PATH}"
        )

    with open(YOLO_MODEL_OUTPUT_PATH, "r") as f:
        content = f.read().strip()

    try:
        occupied_spaces = int(content)
    except ValueError:
        raise ValueError(
            f"Invalid content in YOLO model output file: {content}. Expected an integer."
        )

    return occupied_spaces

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

    # Read the YOLO model output to get the number of occupied spaces.
    occupied_spaces = get_yolo_output()
    if not 0 <= occupied_spaces <= PARKING_CAPACITY:
        raise ValueError(
            f"Occupied spaces must be between 0 and {PARKING_CAPACITY}; "
            f"received {occupied_spaces}."
        )

    model_input = torch.tensor([[float(time_value)]], dtype=torch.float32)
    live_occupancy_percent = occupied_spaces / PARKING_CAPACITY * 100

    # Blend the live occupancy percentage with each time-based weekday forecast.
    with torch.no_grad():
        model_predictions = load_model()(model_input).squeeze(0).tolist()

    return [
        max(
            0.0,
            min(
                100.0,
                LIVE_OCCUPANCY_WEIGHT * live_occupancy_percent
                + (1 - LIVE_OCCUPANCY_WEIGHT) * prediction,
            ),
        )
        for prediction in model_predictions
    ]
