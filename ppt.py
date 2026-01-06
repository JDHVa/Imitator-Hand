import cv2
import mediapipe as mp
import random
from src import utils
import time
import pyttsx3
import serial

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
arduino = serial.Serial("COM9", 9600)

dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
}

engine = pyttsx3.init()

engine.setProperty("rate", 150)
voices = engine.getProperty("voices")
engine.setProperty("voice", voices[0].id)


cap = cv2.VideoCapture(0)


def ppt():

    opciones = ["Piedra", "Papel", "Tijera"]
    opcion_maquina = random.choice(opciones)
    engine.say("¿Estás listo?, En 5 segundo la mano tomara su decision")
    engine.runAndWait()
    arduino.write(opcion_maquina)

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

                        ang_servo = utils.map_value(ang_geometrico, 170, 60, 0, 180)

                        if ang_servo >= 10:
                            angulos_estado[dedo] = bool(False)  # Dedo flexionado
                        else:
                            angulos_estado[dedo] = bool(True)  # Dedo extendido

                        angulos_servo[dedo] = int(ang_servo)

                        cv2.putText(
                            frame,
                            f"{dedo}: {ang_servo:.0f}: {angulos_estado[dedo]}",
                            (10, list(dedos_joints.keys()).index(dedo) * 30 + 30),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.8,
                            (0, 0, 255),
                            2,
                        )
                        if len(angulos_estado) == 5:

                            dedos_extendidos = list(angulos_estado.values()).count(True)
                            dedos_flexionados = list(angulos_estado.values()).count(
                                False
                            )

                            gesto_detectado = ""
                            if dedos_extendidos == 5:
                                gesto_detectado = "Papel"

                            elif dedos_flexionados == 5:
                                gesto_detectado = "Piedra"

                            elif (
                                angulos_estado["Indice"]
                                and angulos_estado["Medio"]
                                and not angulos_estado["Anular"]
                                and not angulos_estado["Menique"]
                                and not angulos_estado["Pulgar"]
                            ):
                                gesto_detectado = "Tijera"
                            else:
                                gesto_detectado = "Ninguno"

                            cv2.putText(
                                frame,
                                gesto_detectado,
                                (10, 450),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                1.5,
                                (255, 0, 0),
                                3,
                            )

            cv2.imshow("Angulos de la Mano", frame)
            if cv2.waitKey(1) & 0xFF == 27:  # ESC para salir
                break

    cap.release()
    cv2.destroyAllWindows()


ppt()
