import cv2
import time

cap = cv2.VideoCapture("/dev/video0", cv2.CAP_V4L2)

# Configure webcam before reading frames
cap.set(cv2.CAP_PROP_FOURCC,
        cv2.VideoWriter_fourcc(*'YUYV'))
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
cap.set(cv2.CAP_PROP_FPS, 10)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

print("Camera opened:", cap.isOpened())
print("Width:", cap.get(cv2.CAP_PROP_FRAME_WIDTH))
print("Height:", cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print("FPS:", cap.get(cv2.CAP_PROP_FPS))

for i in range(10):
    ret, frame = cap.read()

    if ret:
        print(f"Frame {i}: {frame.shape}")
    else:
        print(f"Frame {i}: Failed")

    time.sleep(0.1)

cap.release()