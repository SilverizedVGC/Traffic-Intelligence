from ultralytics import YOLO

model = YOLO("yolo26m.pt")

model.train(data = "dataset_custom.yaml", imgsz = 640, batch = 8, epochs = 125, workers = 0, device = 0)