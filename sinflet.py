import cv2
import time
import math
import serial
import mediapipe as mp

# --- Módulos de MediaPipe ---
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

# --- Lógica y Constantes del Script ---


def angulo(p1, p2, p3):
    """Calcula el ángulo formado por tres puntos en el espacio."""
    v1 = [p1.x - p2.x, p1.y - p2.y, p1.z - p2.z]
    v2 = [p3.x - p2.x, p3.y - p2.y, p3.z - p2.z]

    dot = sum([v1[i] * v2[i] for i in range(3)])
    norm1 = math.sqrt(sum([v1[i] ** 2 for i in range(3)]))
    norm2 = math.sqrt(sum([v2[i] ** 2 for i in range(3)]))

    # Añadimos 1e-6 para evitar división por cero
    cos_theta = dot / (norm1 * norm2 + 1e-6)

    # Aseguramos que el valor esté en el rango [-1, 1] para acos
    cos_theta = min(1.0, max(-1.0, cos_theta))

    ang = math.degrees(math.acos(cos_theta))
    return ang


# Define las articulaciones (landmarks) para calcular el ángulo de cada dedo
dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
}


class HandTracker:
    def __init__(self):
        """
        Inicializa el tracker.
        - port: El puerto COM donde está conectado el Arduino.
        - baud_rate: La velocidad de baudios (debe coincidir con la del Arduino).

        self.arduino = self.connect_arduino(port, baud_rate)
        self.cap = None"""
        self.show_landmarks = (
            True  # Puedes cambiar esto a False si no quieres ver los puntos
        )

        '''def connect_arduino(self, port, baud_rate):
            """
            Intenta establecer conexión con el Arduino en el puerto especificado.
            """
            try:
                arduino = serial.Serial(port, baud_rate, timeout=1)
                time.sleep(2)  # Espera a que la conexión se establezca
                print(f"✅ Conexión con Arduino establecida en {port}.")
                return arduino
            except serial.SerialException as e:
                print(f"❌ Error al conectar con Arduino: {e}")
                print("Funcionando en modo 'sin conexión'. No se enviarán datos.")
                return None

        def send_data_to_arduino(self, data_string: str):
            """
            Envía la cadena de datos al Arduino si está conectado.
            """
            if self.arduino and self.arduino.is_open:
                try:
                    self.arduino.write(data_string.encode("utf-8"))
                    # Imprimimos solo si el envío es exitoso
                    print(f"Enviando: {data_string.strip()}")
                except Exception as e:
                    print(f"Error al enviar datos: {e}")
            else:
                # No imprimimos nada si el Arduino no está conectado para evitar spam
                pass'''

    def run(self):
        """
        Inicia el bucle principal de captura y procesamiento de la cámara.
        """
        self.cap = cv2.VideoCapture(
            0
        )  # Inicia la captura de la cámara (usualmente la 0)

        # Configura MediaPipe Hands
        with mp_hands.Hands(
            static_image_mode=False,  # Modo video
            max_num_hands=1,  # Detectar solo una mano
            min_detection_confidence=0.8,  # Confianza mínima de detección
        ) as hands:

            while self.cap.isOpened():
                ret, frame = self.cap.read()
                if not ret:
                    print("Ignorando frame vacío de la cámara.")
                    continue

                # Voltea la imagen horizontalmente (efecto espejo)
                frame = cv2.flip(frame, 1)

                # Convierte de BGR (OpenCV) a RGB (MediaPipe)
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                # Deshabilita la escritura en el frame para mejorar rendimiento
                frame_rgb.flags.writeable = False

                # Procesa la imagen y detecta las manos
                results = hands.process(frame_rgb)

                # Vuelve a habilitar la escritura para dibujar
                frame.flags.writeable = True

                # Lógica de detección (Modo Imitador)
                if results.multi_hand_landmarks:
                    hand_landmarks = results.multi_hand_landmarks[0]

                    # Dibuja los landmarks si está habilitado
                    if self.show_landmarks:
                        mp_drawing.draw_landmarks(
                            frame, hand_landmarks, mp_hands.HAND_CONNECTIONS
                        )

                    # --- Cálculo de Ángulos y Envío de Datos ---
                    angulos_servo = {}
                    for dedo, (p1_idx, p2_idx, p3_idx) in dedos_joints.items():

                        # Obtiene los puntos de referencia (landmarks)
                        p1 = hand_landmarks.landmark[p1_idx]
                        p2 = hand_landmarks.landmark[p2_idx]
                        p3 = hand_landmarks.landmark[p3_idx]

                        # Calcula el ángulo geométrico
                        ang_geometrico = angulo(p1, p2, p3)

                        # Convierte el ángulo geométrico a ángulo de servo
                        # (Esto es una simplificación, tu lógica original era más binaria)
                        ang_servo = 180 - ang_geometrico

                        # Lógica binaria (extendido o cerrado) de tu script original
                        es_extendido = ang_servo <= 11  # Umbral de "extendido"

                        if dedo == "Pulgar":
                            arduino_servo = 0 if es_extendido else 120
                        else:
                            arduino_servo = 0 if es_extendido else 180

                        angulos_servo[dedo] = int(arduino_servo)

                    # Crear la cadena de datos para enviar al Arduino
                    data_string = (
                        f"P{angulos_servo.get('Pulgar', 0)},"
                        f"I{angulos_servo.get('Indice', 0)},"
                        f"M{angulos_servo.get('Medio', 0)},"
                        f"A{angulos_servo.get('Anular', 0)},"
                        f"E{angulos_servo.get('Menique', 0)}\n"
                    )

                    # Enviar los datos
                    # self.send_data_to_arduino(data_string)

                # --- Mostrar la ventana de OpenCV ---
                cv2.imshow("Control de Mano Robotica (Presiona 'q' para salir)", frame)

                # --- Lógica de Salida ---
                # Espera 5ms y comprueba si se presionó la tecla 'q'
                if cv2.waitKey(5) & 0xFF == ord("q"):
                    print("Cerrando aplicación...")
                    break

        # --- Limpieza al salir del bucle ---
        self.cap.release()
        cv2.destroyAllWindows()
        """if self.arduino and self.arduino.is_open:
            self.arduino.close()
            print("Conexión con Arduino cerrada.")"""


if __name__ == "__main__":

    # --- ¡IMPORTANTE! ---
    # Ajusta este valor al puerto COM donde está tu Arduino
    # Ejemplos: "COM3" (Windows), "/dev/ttyACM0" (Linux), "/dev/cu.usbmodem1411" (Mac)    # -------------------

    tracker = HandTracker()
    tracker.run()
