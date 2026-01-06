import cv2
import mediapipe as mp
import random
from src import utils
import time
import time

try:
    import serial
except ImportError as e:
    print("No se ha importado serial")
    serial = None


    try:
        arduino = serial.Serial(port='COM5', 9600, timeout=1)
        time.sleep(2)
        print("Conexión con Arduino establecida.")
    except serial.SerialException as e:
        print(f"Error al conectar con Arduino: {e}")
        arduino = None

    return arduino


def send_angles(serial, angles: dict, debug: bool = False) -> None:
    if serial and serial.is_open:
        data_string = (
            f"P{angles.get('Pulgar', 0)},"
            f"I{angles.get('Indice', 0)},"
            f"M{angles.get('Medio', 0)},"
            f"A{angles.get('Anular', 0)},"
            f"E{angles.get('Menique', 0)}\n"
        )

        try:
            serial.write(data_string.encode("utf-8"))
            if debug:
                print(f"Enviando: {data_string.strip()}")

        except serial.SerialException as e:
            print(f"Error al enviar datos: {e}")
    else:
        print("Serial no está abierto.")


mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
}


cap = cv2.VideoCapture(0)


def ppt():
    resultado_ronda = "Indenterminado"
    opciones = ["Piedra", "Papel", "Tijera"]
    opcion_maquina = random.choice(opciones)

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
                            f"{dedo}: {x:.0f}: {angulos_estado[dedo]}",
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
                            elif True == angulos_estado["Medio"]:
                                gesto_detectado = "Dedo Malo"
                            # elif True == angulos_estado["Pulgar"]:
                            #   gesto_detectado = "Detener"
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

                            gesto_estable = gesto_detectado

                            print(opcion_maquina)
                            resultado_ronda = "Muestra la mano!"
                            if gesto_estable == opcion_maquina:
                                resultado_ronda = "EMPATE"
                            elif (
                                (
                                    gesto_estable == "Piedra"
                                    and opcion_maquina == "Tijera"
                                )
                                or (
                                    gesto_estable == "Papel"
                                    and opcion_maquina == "Piedra"
                                )
                                or (
                                    gesto_estable == "Tijera"
                                    and opcion_maquina == "Papel"
                                )
                            ):
                                resultado_ronda = "GANASTE!"
                            else:
                                resultado_ronda = "GANA MAQUINA"

                            cv2.putText(
                                frame,
                                gesto_detectado,
                                (10, 450),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                1.5,
                                (255, 0, 0),
                                3,
                            )
                            cv2.putText(
                                frame,
                                resultado_ronda,
                                (200, 450),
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
