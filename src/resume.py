from ultralytics import YOLO

# Load the partially trained model. Note that it may need a bit more refining so use last.pt not best.pt
model = YOLO("runs/detect/train2/weights/last.pt") 

# Resume training
model.train(resume=True)

# If to add new epochs, then yeah...
# model.train(data = "dataset_custom.yaml", epochs=50)
