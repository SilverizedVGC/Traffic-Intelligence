from pathlib import Path

import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as f
from sklearn.model_selection import train_test_split as tts

# Shared with the website so training and predictions scale values the same way.
from predictor import DAYS, OCCUPANCY_SCALE, encode_time

# scikit-learn library
# model
class predict(nn.Module):
    # Input: time (e.g. 700, 705, ...); outputs: weekday occupancy percentages.
    def __init__(self, inputs=1, l1=16, l2=16, output=5):
        super().__init__()
        self.n1 = nn.Linear(inputs, l1)
        self.n2 = nn.Linear(l1, l2)
        self.out = nn.Linear(l2, output)

    def forward(self, x):
        x = f.relu(self.n1(x))
        x = f.relu(self.n2(x))
        x = self.out(x)
        return x

# randomize
torch.manual_seed(121702)

# Column 200 is the time input; columns 201-205 are weekday occupancy percentages.
data_template = pd.read_csv(Path(__file__).resolve().with_name("parkingdata.csv"))

# Scale both sides to 0-1: time of day within 07:00-21:00, occupancy as a fraction.
X = encode_time(data_template["200"].to_numpy(dtype=float)).reshape(-1, 1)
Y = data_template[["201", "202", "203", "204", "205"]].to_numpy(dtype=float) / OCCUPANCY_SCALE

# train/test split
X_train, X_test, Y_train, Y_test = tts(X, Y, test_size=0.2, random_state=42)

# convert arrays to tensors
X_train = torch.tensor(X_train, dtype=torch.float32)
X_test = torch.tensor(X_test, dtype=torch.float32)
Y_train = torch.tensor(Y_train, dtype=torch.float32)
Y_test = torch.tensor(Y_test, dtype=torch.float32)

predict2 = predict(inputs=X_train.shape[1])

# model parameters
parameter = nn.MSELoss()
optimizer = torch.optim.Adam(predict2.parameters(), lr=0.01)

# training
epochs = 5000
losses = []
for i in range(epochs):
    Y_prediction = predict2(X_train)
    loss = parameter(Y_prediction, Y_train)
    losses.append(loss.detach().numpy())

    if i % 500 == 0:
        print(f"Run {i}, typical error {loss.sqrt().item() * OCCUPANCY_SCALE:.1f} points")

    optimizer.zero_grad()
    loss.backward()
    optimizer.step()

# typical error for each weekday on data the model never trained on, in percentage points
predict2.eval()

with torch.no_grad():
    Y_final = predict2(X_test)

    for i, day in enumerate(DAYS):
        day_error = parameter(Y_final[:, i], Y_test[:, i]).sqrt().item() * OCCUPANCY_SCALE
        print(f"{day}: typical error on held-out times {day_error:.1f} points")

model_path = Path(__file__).resolve().with_name("predictv2_weights.pth")
torch.save(predict2.state_dict(), model_path)
print(f"Saved trained model weights to {model_path}")
