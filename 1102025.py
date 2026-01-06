import cv2
import mediapipe as mp
import math
import serial
from src import utils
import random
import time  # NUEVO: Para añadir una pequeña pausa

# --- Conexión con Arduino ---
# MODIFICADO: Asegúrate de que el puerto 'COMx' sea el correcto para tu Arduino.
# Puedes verlo en el IDE de Arduino en Herramientas > Puerto.
# También he añadido un try-except para manejar errores si el puerto no está disponible.
try:
    arduino = serial.Serial("COM9", 9600, timeout=1)
    time.sleep(2)  # NUEVO: Esperamos a que se establezca la conexión
    print("Conexión con Arduino establecida.")
except serial.SerialException as e:
    print(f"Error al conectar con Arduino: {e}")
    arduino = None

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils


# --- Función para calcular ángulo (sin cambios) ---
def angulo(p1, p2, p3):
    v1 = [p1.x - p2.x, p1.y - p2.y, p1.z - p2.z]
    v2 = [p3.x - p2.x, p3.y - p2.y, p3.z - p2.z]
    dot = sum([v1[i] * v2[i] for i in range(3)])
    norm1 = math.sqrt(sum([v1[i] ** 2 for i in range(3)]))
    norm2 = math.sqrt(sum([v2[i] ** 2 for i in range(3)]))
    cos_theta = dot / (norm1 * norm2 + 1e-6)
    ang = math.degrees(math.acos(cos_theta))
    return ang


# NUEVO: Función para mapear un valor de un rango a otro
def mapear(valor, de_min, de_max, a_min, a_max):
    # Evita divisiones por cero
    if de_max - de_min == 0:
        return a_min
    # Calcula el valor mapeado
    valor_mapeado = (valor - de_min) * (a_max - a_min) / (de_max - de_min) + a_min
    # Limita el valor al rango de destino [a_min, a_max]
    return max(min(valor_mapeado, a_max), a_min)


# MODIFICADO: Definimos la articulación principal para cada dedo que controlará el servo
dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
}

cap = cv2.VideoCapture(0)
resultado_ronda = "Indenterminado"
countdown_timer = 0
opciones = ["Piedra", "Papel", "Tijera"]
opcion_maquina = random.choice(opciones)
gesto_estable = ""

with mp_hands.Hands(
    static_image_mode=False, max_num_hands=1, min_detection_confidence=0.9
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
                    ang_servo = x

                    if ang_servo > 11:
                        angulos_estado[dedo] = False  # Dedo flexionado
                    else:
                        angulos_estado[dedo] = True  # Dedo extendido

                    # --- Control especial para el pulgar ---
                    if dedo == "Pulgar":
                        if angulos_estado[dedo]:
                            arduino_servo = 0
                        else:
                            arduino_servo = 120
                    else:
                        # Lógica para otros dedos
                        if angulos_estado[dedo]:
                            arduino_servo = 180
                        else:
                            arduino_servo = 0

                    angulos_servo[dedo] = int(arduino_servo)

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
                    dedos_flexionados = list(angulos_estado.values()).count(False)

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

                    cv2.putText(
                        frame,
                        resultado_ronda,
                        (200, 450),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1.5,
                        (255, 0, 0),
                        3,
                    )

                    if arduino and arduino.is_open:
                        data_string = (
                            f"P{angulos_servo['Pulgar']},"
                            f"I{angulos_servo['Indice']},"
                            f"M{angulos_servo['Medio']},"
                            f"A{angulos_servo['Anular']},"
                            f"E{angulos_servo['Menique']}\n"
                        )
                    # Enviamos la cadena de datos codificada en bytes
                    arduino.write(data_string.encode("utf-8"))
                print(f"Enviando: {data_string.strip()}")  # Para depurar en consol

        cv2.imshow("Control de Mano Robótica", frame)
        if cv2.waitKey(1) & 0xFF == 27:  # ESC para salir
            break

cap.release()
cv2.destroyAllWindows()

if arduino and arduino.is_open:
    arduino.close()
    print("Conexión con Arduino cerrada.")
