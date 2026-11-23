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

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

# Predictions cover the hours in parkingdata.csv, in 5-minute steps.
FIRST_TIME = 700
LAST_TIME = 2100

# The network trains and runs on scaled values: time of day as a fraction of
# the 07:00-21:00 window (0 to 1) and occupancy as a fraction (0 to 1). With
# raw HHMM values (700-2100) and raw percentages (0-100) it got stuck near a
# straight line, about 21 points off on held-out data; scaled, it is about
# 2 points off. predictv2.py imports these so training and inference match.
OCCUPANCY_SCALE = 100.0


def hhmm_to_minutes(time_value):
    # Works on a single number or a whole numpy column.
    return (time_value // 100) * 60 + time_value % 100


def encode_time(time_value):
    first = hhmm_to_minutes(FIRST_TIME)
    last = hhmm_to_minutes(LAST_TIME)
    return (hhmm_to_minutes(time_value) - first) / (last - first)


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
    weights_path = Path(__file__).resolve().with_name("predictv2_weights.pth")
    weights = torch.load(weights_path, map_location="cpu", weights_only=True)
    model.load_state_dict(weights)
    model.eval()
    return model


def validate_time(time_value):
    if (
        isinstance(time_value, bool)
        or not isinstance(time_value, (int, float))
        or int(time_value) != time_value
    ):
        raise ValueError("Prediction time must be a valid HHMM value.")

    time_value = int(time_value)
    minute = time_value % 100
    if not (FIRST_TIME <= time_value <= LAST_TIME and minute < 60 and minute % 5 == 0):
        raise ValueError("Prediction time must be between 0700 and 2100 in 5-minute increments.")
    return time_value


def forecast_occupancy(time_value):
    """Model-only occupancy percentages for Monday-Friday at this time of day."""
    time_value = validate_time(time_value)
    model_input = torch.tensor([[encode_time(float(time_value))]], dtype=torch.float32)
    with torch.no_grad():
        scaled = load_model()(model_input).squeeze(0).tolist()
    return [max(0.0, min(100.0, value * OCCUPANCY_SCALE)) for value in scaled]


def predict_occupancy(time_value, live_day_index=None):
    """One entry per weekday with the model forecast and the value to display.

    The camera count in spaces_occupied.txt describes the garage right now, so
    it is blended only into today's row (live_day_index: 0 = Monday) when the
    prediction is for the current time. Every other row is the model forecast.
    """
    forecasts = forecast_occupancy(time_value)

    live_occupancy_percent = None
    occupied_spaces = None
    if live_day_index is not None:
        # Read the YOLO model output to get the number of occupied spaces.
        occupied_spaces = get_yolo_output()
        if not 0 <= occupied_spaces <= PARKING_CAPACITY:
            raise ValueError(
                f"Occupied spaces must be between 0 and {PARKING_CAPACITY}; "
                f"received {occupied_spaces}."
            )
        live_occupancy_percent = occupied_spaces / PARKING_CAPACITY * 100

    results = []
    for index, forecast in enumerate(forecasts):
        uses_live_count = index == live_day_index
        if uses_live_count:
            shown = (
                LIVE_OCCUPANCY_WEIGHT * live_occupancy_percent
                + (1 - LIVE_OCCUPANCY_WEIGHT) * forecast
            )
        else:
            shown = forecast
        results.append(
            {
                "day": DAYS[index],
                "forecastPercent": forecast,
                "occupancyPercent": max(0.0, min(100.0, shown)),
                "usesLiveCount": uses_live_count,
                "liveOccupiedSpaces": occupied_spaces if uses_live_count else None,
            }
        )
    return results
