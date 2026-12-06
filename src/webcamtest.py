import cv2

cap = cv2.VideoCapture(1, cv2.CAP_V4L2)

print("Camera opened:", cap.isOpened())

if cap.isOpened():
    ret, frame = cap.read()

    print("Frame received:", ret)

    if ret:
        cv2.imshow("Webcam Test", frame)
        cv2.waitKey(0)

cap.release()
cv2.destroyAllWindows()