from pathlib import Path

import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as f
from sklearn.model_selection import train_test_split as tts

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
data_template = pd.read_csv(Path(__file__).resolve().with_name("parkingdata_south_mock.csv"))

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

X = data_template["200"].to_numpy(dtype=float).reshape(-1, 1)
Y = data_template[["201", "202", "203", "204", "205"]].to_numpy(dtype=float)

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

    if i % 5 == 0:
        print(f"Run {i}, loss {loss}")

    optimizer.zero_grad()
    loss.backward()
    optimizer.step()

# calculate loss for each weekday
predict2.eval()

with torch.no_grad():
    Y_final = predict2(X_train)

    for i, day in enumerate(DAYS):
        day_loss = parameter(Y_final[:, i], Y_train[:, i])
        print(f"{day}: loss {day_loss.item():.2f}")
        
model_path = Path(__file__).resolve().with_name("south_garage_weights.pth")
torch.save(predict2.state_dict(), model_path)
print(f"Saved trained model weights to {model_path}")
