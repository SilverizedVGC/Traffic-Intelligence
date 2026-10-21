import torch
import torch.nn as nn
import torch.nn.functional as f
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split as tts

# scikit-learn library
# model
class predict(nn.Module):
    # input: time (e.g. 700, 705, ...)
    # output: predicted occupancy for the next 5 time slots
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

# training data: column 200 is time; columns 201-205 are target occupancy values
# convert to feature matrix with shape [n_samples, 1]
data_template = pd.read_csv(Path(__file__).resolve().with_name("parkingdata.csv"))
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
    Y_prediction = predict2.forward(X_train)
    loss = parameter(Y_prediction, Y_train)
    losses.append(loss.detach().numpy())

    if i % 5 == 0:
        print(f"Run {i}, loss {loss}")

    optimizer.zero_grad()
    loss.backward()
    optimizer.step()

model_path = Path(__file__).resolve().with_name("predictv2_weights.pth")
torch.save(predict2.state_dict(), model_path)
print(f"Saved trained model weights to {model_path}")


