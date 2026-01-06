import cv2
import time
import math
import socket  # Usamos socket, no serial
import mediapipe as mp

# --- Módulos de MediaPipe ---
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

# --- Funciones de Lógica y Cálculo (Sin cambios) ---


def angulo(p1, p2, p3):
    """Calcula el ángulo formado por tres puntos en el espacio."""
    v1 = [p1.x - p2.x, p1.y - p2.y, p1.z - p2.z]
    v2 = [p3.x - p2.x, p3.y - p2.y, p3.z - p2.z]

    dot = sum([v1[i] * v2[i] for i in range(3)])
    norm1 = math.sqrt(sum([v1[i] ** 2 for i in range(3)]))
    norm2 = math.sqrt(sum([v2[i] ** 2 for i in range(3)]))

    cos_theta = dot / (norm1 * norm2 + 1e-6)
    cos_theta = min(1.0, max(-1.0, cos_theta))

    ang = math.degrees(math.acos(cos_theta))
    return ang


dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
}


# --- Bucle Principal de Ejecución ---

if __name__ == "__main__":

    # --- Configuración de Red ---
    # ¡IMPORTANTE! Esta es la IP que te dio el ESP32 en el Monitor Serial
    ESP32_IP = "IP_DEL_ESP32_AQUI"  # Ejemplo: "192.168.1.105"

    # Puerto para enviar ángulos (debe coincidir con el ESP32)
    UDP_PORT = 12345

    # URL del stream de video (del Monitor Serial del ESP32)
    STREAM_URL = f"http://{ESP32_IP}/stream"

    # Configurar el socket UDP (para enviar datos)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    print(f"Enviando ángulos a {ESP32_IP}:{UDP_PORT}")

    # --- Configuración de Cámara (MODIFICADO) ---
    SHOW_LANDMARKS = True

    # ¡MODIFICADO! Conectamos al stream de la ESP32-CAM
    print(f"Conectando al stream de la cámara en: {STREAM_URL}")
    cap = cv2.VideoCapture(STREAM_URL)

    # Pequeña espera para que la conexión del stream se establezca
    time.sleep(2.0)

    print("Iniciando bucle de procesamiento. Presiona 'q' en la ventana para salir.")

    # Configura e inicia MediaPipe Hands
    with mp_hands.Hands(
        static_image_mode=False, max_num_hands=1, min_detection_confidence=0.8
    ) as hands:

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                print("Error: No se pudo leer el frame del stream. Reconectando...")
                cap.release()
                cap = cv2.VideoCapture(STREAM_URL)
                time.sleep(1)
                continue

            # El stream del ESP32-CAM no necesita ser volteado (flip)
            # frame = cv2.flip(frame, 1) # <--- Comentamos o eliminamos esto

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(frame_rgb)

            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]

                if SHOW_LANDMARKS:
                    mp_drawing.draw_landmarks(
                        frame, hand_landmarks, mp_hands.HAND_CONNECTIONS
                    )

                # --- Cálculo de Ángulos (Sin cambios) ---
                angulos_servo = {}
                for dedo, (p1_idx, p2_idx, p3_idx) in dedos_joints.items():
                    p1 = hand_landmarks.landmark[p1_idx]
                    p2 = hand_landmarks.landmark[p1_idx]
                    p3 = hand_landmarks.landmark[p1_idx]

                    ang_geometrico = angulo(p1, p2, p3)
                    ang_servo = 180 - ang_geometrico
                    es_extendido = ang_servo <= 11

                    if dedo == "Pulgar":
                        arduino_servo = 0 if es_extendido else 120
                    else:
                        arduino_servo = 0 if es_extendido else 180

                    angulos_servo[dedo] = int(arduino_servo)

                # --- Creación de la cadena de datos ---
                data_string = (
                    f"P{angulos_servo.get('Pulgar', 0)},"
                    f"I{angulos_servo.get('Indice', 0)},"
                    f"M{angulos_servo.get('Medio', 0)},"
                    f"A{angulos_servo.get('Anular', 0)},"
                    f"E{angulos_servo.get('Menique', 0)}\n"
                )

                # --- Envío de Datos por Wi-Fi (UDP) ---
                try:
                    sock.sendto(data_string.encode("utf-8"), (ESP32_IP, UDP_PORT))
                    print(f"Enviando: {data_string.strip()}")
                except Exception as e:
                    print(f"Error al enviar datos por UDP: {e}")

            # --- Mostrar la ventana de OpenCV ---
            cv2.imshow("Procesando Stream de ESP32-CAM (Presiona 'q')", frame)

            if cv2.waitKey(5) & 0xFF == ord("q"):
                print("Cerrando aplicación...")
                break

    # --- Limpieza ---
    cap.release()
    cv2.destroyAllWindows()
    sock.close()
    print("Socket y cámara cerrados. Programa finalizado.")
