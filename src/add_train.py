from ultralytics import YOLO

model = YOLO("yolov26_custom.pt")

model.train(data = "dataset_custom.yaml", imgsz = 640, batch = 8, epochs = 30, workers = 0, device = 0)