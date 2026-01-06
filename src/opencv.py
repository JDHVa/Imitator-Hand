import mediapipe as mp
import cv2

import base64
import time

import utils
import arduino

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
}


def update_camera(cap, image_flet, page, serial):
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
                    angulos_estado = {}

                    for dedo, (p1_idx, p2_idx, p3_idx) in dedos_joints.items():

                        p1 = hand_landmarks.landmark[p1_idx]
                        p2 = hand_landmarks.landmark[p2_idx]
                        p3 = hand_landmarks.landmark[p3_idx]

                        ang_geometrico = utils.angle(p1, p2, p3)
                        x = 180 - ang_geometrico
                        # ang_servo = utils.map_value(ang_geometrico, 170, 60, 0, 180)
                        ang_servo = x

                        if ang_servo >= 8:
                            angulos_estado[dedo] = bool(False)  # Dedo flexionado
                            arduino_servo = 180
                        else:
                            angulos_estado[dedo] = bool(True)  # Dedo extendido
                            arduino_servo = 0

                        angulos_servo[dedo] = int(arduino_servo)

                        cv2.putText(
                            frame,
                            f"{dedo}: {ang_servo:.0f}",
                            (10, list(dedos_joints.keys()).index(dedo) * 30 + 30),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.8,
                            (0, 0, 255),
                            2,
                        )

                    if serial and serial.is_open:
                        arduino.send_angles(serial, arduino_servo, True)

            _, buffer = cv2.imencode(".png", frame)
            img_base64 = base64.b64encode(buffer).decode()

            image_flet.src_base64 = img_base64
            page.update()
            time.sleep(0.0001)
