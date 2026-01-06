import cv2
import time

cap = cv2.VideoCapture(0)
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    tiempo = 3
    for i in tiempo:
        cv2.putText(
            frame,
            i,
            (200, 450),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.5,
            (255, 0, 0),
            3,
        )

    cv2.imshow("Angulos de la Mano", frame)
    if cv2.waitKey(1) & 0xFF == 27:  # ESC para salir
        break
