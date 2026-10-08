import torch
import torch.nn as nn 
import torch.nn.functional as f
import pandas as pd
from sklearn.model_selection import train_test_split as tts
#scikit learn library 
#model
class predict(nn.Module):
    #input: Hour, Minutes, Occupancy
    #output: predicted occupancy 30 minutes later 
    def __init__(self,inputs=135, l1=4,l2=4,output=5):
        #hidden layers of the neural network. Simple for now, so just 4 nodes and 2 layers 
        super().__init__()
        self.n1 = nn.Linear(inputs,l1)
        self.n2 = nn.Linear(l1,l2)
        self.out = nn.Linear(l2,output)
    def forward(self,x):
        #move from layer to end
         #rectified linear unit; if output less than 0, = 0
        x=f.relu(self.n1(x))
        x=f.relu(self.n2(x))
        x=self.out(x)
        return x
#randomize
torch.manual_seed(121702)
predict_model = predict()



data_template = pd.read_csv("parkingdata.csv")
#should be executed in the same folder as the csv file for now 

#training template
X = data_template["200"]
#x = time 
Y = data_template[["200","202","203","204","205"]]
#y = occupancy on each day 

#convert to array 
X = X.values
Y = Y.values

#tts, train test split 
X_train,X_test,Y_train,Y_test = tts(X,Y,test_size = 0.2)

#convert array to tensors
X_train = torch.Tensor(X_train)
X_test = torch.Tensor(X_test)
Y_train = torch.Tensor(Y_train)
Y_test = torch.Tensor(Y_test) 
predict2 = predict()

#Model parameters
parameter = nn.CrossEntropyLoss()
#Optimizer, learning rate, 
optimizer = torch.optim.Adam(predict2.parameters(),lr = 0.1)
#Adamlearning rate set to 0.1 for now due to limited sample size )

#Training
epochs = 50 
#adjust epochs if not accurate enough, increase 
losses = []
for i in range(epochs):
    Y_prediction = predict2.forward(X_train)
    #send the time?
    loss = f.cross_entropy(Y_train,Y[0],5)
    losses.append(loss.detach().numpy())

    if i % 5 == 0:
        print(f'Run {i}, loss {loss}')

    optimizer.zero_grad()
    loss.backward()
    optimizer.step()


