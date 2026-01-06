import cv2
import mediapipe as mp
import math
import serial
import time
import random

# --- Conexión Arduino ---
"""try:
    arduino = serial.Serial("COM9", 9600, timeout=1)
    time.sleep(2)
except serial.SerialException as e:
    print(f"No se pudo conectar: {e}")
    arduino = None"""


# --- Funciones para el modelo 1 (imitador) ---
def angulo(p1, p2, p3):
    v1 = [p1.x - p2.x, p1.y - p2.y, p1.z - p2.z]
    v2 = [p3.x - p2.x, p3.y - p2.y, p3.z - p2.z]
    dot = sum([v1[i] * v2[i] for i in range(3)])
    norm1 = math.sqrt(sum([v1[i] ** 2 for i in range(3)]))
    norm2 = math.sqrt(sum([v2[i] ** 2 for i in range(3)]))
    cos_theta = dot / (norm1 * norm2 + 1e-6)
    return math.degrees(math.acos(cos_theta))


def mapear(valor, de_min, de_max, a_min, a_max):
    if de_max - de_min == 0:
        return a_min
    valor_mapeado = (valor - de_min) * (a_max - a_min) / (de_max - de_min) + a_min
    return max(min(valor_mapeado, a_max), a_min)


dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
}


# --- Funciones para modelo 2 (Piedra Papel Tijera) ---
def iniciar_ronda():
    """if arduino:
    arduino.write(b"START\n")
    eleccion = arduino.readline().decode().strip()
    print("La máquina eligió:", ["Piedra", "Papel", "Tijera"][int(eleccion)])"""


# --- Funciones para modelo 3 (Gestos predefinidos) ---
def enviar_gesto(gesto_id):
    """if arduino:
    arduino.write(f"G{gesto_id}\n".encode())"""


# --- Selección de modelo ---
modelo = input("Selecciona modelo (1: Imitador, 2: P/P/T, 3: Gestos predefinidos): ")

if modelo == "1":
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    cap = cv2.VideoCapture(0)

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
                    for dedo, (p1, p2, p3) in dedos_joints.items():
                        ang = angulo(
                            hand_landmarks.landmark[p1],
                            hand_landmarks.landmark[p2],
                            hand_landmarks.landmark[p3],
                        )
                        if dedo == "Pulgar":
                            angulos_servo[dedo] = int(0 if ang < 90 else 120)
                        else:
                            angulos_servo[dedo] = int(180 if ang < 90 else 0)
                    """if arduino:"""
                    data_string = f"P{angulos_servo['Pulgar']},I{angulos_servo['Indice']},M{angulos_servo['Medio']},A{angulos_servo['Anular']},E{angulos_servo['Menique']}\n"
                    """arduino.write(data_string.encode())"""
            cv2.imshow("Mano Robótica", frame)
            if cv2.waitKey(1) & 0xFF == 27:
                break
    cap.release()
    cv2.destroyAllWindows()

elif modelo == "2":
    input("Presiona ENTER para iniciar la ronda Piedra/Papel/Tijera...")
    iniciar_ronda()

elif modelo == "3":
    print("Gestos disponibles: 0,1,2")
    gesto = int(input("Elige el gesto: "))
    enviar_gesto(gesto)

if arduino and arduino.is_open:
    arduino.close()
