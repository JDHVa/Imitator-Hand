import cv2
import mediapipe as mp
import math
import serial

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils


# Función para calcular ángulo
def angulo(p1, p2, p3):
    v1 = [p1.x - p2.x, p1.y - p2.y, p1.z - p2.z]
    v2 = [p3.x - p2.x, p3.y - p2.y, p3.z - p2.z]

    dot = sum([v1[i] * v2[i] for i in range(3)])
    norm1 = math.sqrt(sum([v1[i] ** 2 for i in range(3)]))
    norm2 = math.sqrt(sum([v2[i] ** 2 for i in range(3)]))

    cos_theta = dot / (norm1 * norm2 + 1e-6)
    ang = math.degrees(math.acos(cos_theta))
    return ang


# Definimos articulaciones para cada dedo
# (p1, p2, p3) donde p2 es la articulación a medir
dedos = {
    "Pulgar": [(1, 2, 3), (2, 3, 4)],
    "Indice": [(5, 6, 7), (6, 7, 8)],
    "Medio": [(9, 10, 11), (10, 11, 12)],
    "Anular": [(13, 14, 15), (14, 15, 16)],
    "Meñique": [(17, 18, 19), (18, 19, 20)],
}

cap = cv2.VideoCapture(0)

with mp_hands.Hands(
    static_image_mode=False, max_num_hands=1, min_detection_confidence=0.7
) as hands:
    while True:
        ret, frame = cap.read()

        if not ret:
            break

        frame = cv2.flip(frame, 1)

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(frame_rgb)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    frame, hand_landmarks, mp_hands.HAND_CONNECTIONS
                )

                y_pos = 40
                for dedo, joints in dedos.items():
                    for p1, p2, p3 in joints:
                        a = angulo(
                            hand_landmarks.landmark[p1],
                            hand_landmarks.landmark[p2],
                            hand_landmarks.landmark[p3],
                        )
                        cv2.putText(
                            frame,
                            f"{dedo}:{a:.1f}",
                            (10, y_pos),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.6,
                            (0, 0, 0),
                            2,
                        )
                        y_pos += 20

        cv2.imshow("Angulos de la Mano", frame)
        if cv2.waitKey(1) & 0xFF == 27:  # ESC para salir
            break

cap.release()
cv2.destroyAllWindows()
