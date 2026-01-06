import time
import cv2
import math
import random
import serial
import mediapipe as mp

# ---------- Conexión con Arduino ----------
arduino = serial.Serial("COM5", 9600, timeout=1)
time.sleep(2)  # tiempo para que Arduino reinicie
print("Conexión con Arduino establecida.")

# ---------- Configuración de Mediapipe ----------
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
opciones = ["Piedra", "Papel", "Tijera"]
opcion_maquina = random.choice(opciones)
resultado_ronda = "Indeterminado"


# ---------- Función para calcular ángulos ----------
def angle(p1, p2, p3):
    v1 = [p1.x - p2.x, p1.y - p2.y, p1.z - p2.z]
    v2 = [p3.x - p2.x, p3.y - p2.y, p3.z - p2.z]

    dot = sum(v1[i] * v2[i] for i in range(3))
    norm1 = math.sqrt(sum(v1[i] ** 2 for i in range(3)))
    norm2 = math.sqrt(sum(v2[i] ** 2 for i in range(3)))

    if norm1 == 0 or norm2 == 0:
        return 0.0

    cos_theta = dot / (norm1 * norm2)
    cos_theta = max(min(cos_theta, 1.0), -1.0)

    return math.degrees(math.acos(cos_theta))


# ---------- Bucle principal ----------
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

                    ang_geometrico = angle(p1, p2, p3)
                    x = 180 - ang_geometrico

                    if x >= 8:
                        angulos_estado[dedo] = False  # flexionado
                        arduino_servo = 180
                    else:
                        angulos_estado[dedo] = True  # extendido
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

                # --- Enviar ángulos a Arduino ---
                if arduino.is_open:
                    data_string = (
                        f"P{angulos_servo['Pulgar']},"
                        f"I{angulos_servo['Indice']},"
                        f"M{angulos_servo['Medio']},"
                        f"A{angulos_servo['Anular']},"
                        f"E{angulos_servo['Menique']}\n"
                    )
                    arduino.write(data_string.encode("utf-8"))
                    print(f"Enviando: {data_string.strip()}")

                # --- Detectar gesto ---
                dedos_extendidos = list(angulos_estado.values()).count(True)
                dedos_flexionados = list(angulos_estado.values()).count(False)

                gesto_detectado = "Ninguno"
                if dedos_extendidos == 5:
                    gesto_detectado = "Papel"
                elif dedos_flexionados == 5:
                    gesto_detectado = "Piedra"
                elif angulos_estado["Indice"] and angulos_estado["Medio"]:
                    gesto_detectado = "Tijera"

                # Resultado contra la máquina
                resultado_ronda = "Muestra la mano!"
                if gesto_detectado == opcion_maquina:
                    resultado_ronda = "EMPATE"
                elif (
                    (gesto_detectado == "Piedra" and opcion_maquina == "Tijera")
                    or (gesto_detectado == "Papel" and opcion_maquina == "Piedra")
                    or (gesto_detectado == "Tijera" and opcion_maquina == "Papel")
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
arduino.close()
