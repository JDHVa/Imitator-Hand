import cv2
import mediapipe as mp
import math
from src import utils

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils


# Función para calcular ángulo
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
dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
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

                angulos_servo = {}

                for dedo, (p1_idx, p2_idx, p3_idx) in dedos_joints.items():

                    p1 = hand_landmarks.landmark[p1_idx]
                    p2 = hand_landmarks.landmark[p2_idx]
                    p3 = hand_landmarks.landmark[p3_idx]

                    ang_geometrico = utils.angle(p1, p2, p3)

                    ang_servo = utils.map_value(ang_geometrico, 170, 60, 0, 180)

                    angulos_servo[dedo] = int(ang_servo)

                    cv2.putText(
                        frame,
                        f"{dedo}: {ang_servo:.0f}",
                        (10, list(dedos_joints.keys()).index(dedo) * 30 + 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 0, 255),
                        2,
                    )

        cv2.imshow("Angulos de la Mano", frame)
        if cv2.waitKey(1) & 0xFF == 27:  # ESC para salir
            break

cap.release()
cv2.destroyAllWindows()
