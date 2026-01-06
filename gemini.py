import cv2
import mediapipe as mp
import math
import serial
import random
import time
from src import utils

# Asegúrate de que tu archivo 'utils' esté accesible o reemplaza 'utils.angle'
# Si no tienes 'utils', puedes usar la función 'angulo' que definiste originalmente
# from src import utils

# --- CONFIGURACIÓN DE MODOS ---
# MODO 1: Imitador de Gestos (Envía ángulo en tiempo real)
# MODO 2: Piedra, Papel o Tijera (El Arduino elige y ejecuta)
# MODO 3: Gestos Predefinidos (Control por teclado)
MODO_SELECCIONADO = 0  # 0 para iniciar con el menú

# --- Conexión con Arduino ---
# Ajusta el puerto 'COMx' si es necesario
"""try:
    ARDUINO_PORT = "COM9"
    BAUD_RATE = 9600
    arduino = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"✅ Conexión con Arduino establecida en {ARDUINO_PORT}.")
except serial.SerialException as e:
    print(f"❌ Error al conectar con Arduino: {e}")
    arduino = None"""

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils


# --- Función para calcular ángulo (mantengo la tuya como fallback) ---
def angulo(p1, p2, p3):
    v1 = [p1.x - p2.x, p1.y - p2.y, p1.z - p2.z]
    v2 = [p3.x - p2.x, p3.y - p2.y, p3.z - p2.z]
    dot = sum([v1[i] * v2[i] for i in range(3)])
    norm1 = math.sqrt(sum([v1[i] ** 2 for i in range(3)]))
    norm2 = math.sqrt(sum([v2[i] ** 2 for i in range(3)]))
    cos_theta = dot / (norm1 * norm2 + 1e-6)
    ang = math.degrees(math.acos(cos_theta))
    return ang


# MODIFICADO: Definimos la articulación principal para cada dedo
dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
}

# --- GESTOS PREDEFINIDOS PARA MODO 3 ---
# El formato de la cadena es el mismo que para el modo Imitador: P<ang>,I<ang>,...
GESTOS_PREDEFINIDOS = {
    "1": "P120,I180,M180,A180,E180\n",  # 1: Mano Abierta (Saludo/Dame 5)
    "2": "P0,I0,M0,A0,E0\n",  # 2: Mano Cerrada (Puño/Detente)
    "3": "P0,I180,M0,A0,E0\n",  # 3: Dedo Indice Extendido
    "4": "P120,I180,M180,A0,E0\n",  # 4: Señal de Tijera (aunque esté rotada)
}


def enviar_angulos(angulos_servo):
    """if arduino and arduino.is_open:"""
    data_string = (
        f"P{angulos_servo.get('Pulgar', 0)},"
        f"I{angulos_servo.get('Indice', 0)},"
        f"M{angulos_servo.get('Medio', 0)},"
        f"A{angulos_servo.get('Anular', 0)},"
        f"E{angulos_servo.get('Menique', 0)}\n"
    )
    """try:
            arduino.write(data_string.encode("utf-8"))"""
    print(f"Enviando: {data_string.strip()}")  # Descomentar para depurar
    """except Exception as e:
            print(f"Error al enviar datos: {e}")"""


def mostrar_menu(frame):
    """Dibuja el menú de selección de modo en el frame."""
    cv2.putText(
        frame,
        "--- SELECCION DE MODO ---",
        (50, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 255, 255),
        2,
    )
    cv2.putText(
        frame,
        "1: Imitador de Gestos (Tiempo real)",
        (50, 100),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (200, 200, 255),
        2,
    )
    cv2.putText(
        frame,
        "2: Piedra, Papel o Tijera (Tecla 'R')",
        (50, 140),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (200, 200, 255),
        2,
    )
    cv2.putText(
        frame,
        "3: Gestos Predefinidos (Teclas 1-4)",
        (50, 180),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (200, 200, 255),
        2,
    )
    cv2.putText(
        frame,
        "Presiona 1, 2 o 3 para seleccionar.",
        (50, 250),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2,
    )
    cv2.putText(
        frame,
        "Presiona ESC para salir.",
        (50, 290),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2,
    )


def modo_imitador(frame, hand_landmarks):
    """Lógica para el Modo 1: Imitador de Gestos."""
    angulos_servo = {}

    # 1. Calcular ángulos y estado
    for dedo, (p1_idx, p2_idx, p3_idx) in dedos_joints.items():
        p1 = hand_landmarks.landmark[p1_idx]
        p2 = hand_landmarks.landmark[p2_idx]
        p3 = hand_landmarks.landmark[p3_idx]

        # Uso la función original (si 'utils' no está disponible)
        ang_geometrico = angulo(p1, p2, p3)
        """ang_servo = utils.map_value(ang_geometrico, 170, 60, 0, 180)
        angulos_servo[dedo] = int(ang_servo)"""

        ang_servo = 180 - ang_geometrico  # Mapeo simplificado

        # La lógica de tu código original:
        es_extendido = ang_servo <= 11  # Umbral para dedo extendido

        if dedo == "Pulgar":
            arduino_servo = 0 if es_extendido else 120
        else:
            arduino_servo = 180 if es_extendido else 0

        angulos_servo[dedo] = int(arduino_servo)

        cv2.putText(
            frame,
            f"{dedo}: {ang_servo:.0f}",
            (10, list(dedos_joints.keys()).index(dedo) * 30 + 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            1,
        )

    # 2. Enviar los ángulos
    enviar_angulos(angulos_servo)

    cv2.putText(
        frame,
        "MODO 1: IMITADOR (Tiempo Real)",
        (10, 450),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 255, 0),
        2,
    )


def modo_ppt(frame, key):
    """Lógica para el Modo 2: Piedra, Papel o Tijera."""
    global MODO_SELECCIONADO

    cv2.putText(
        frame,
        "MODO 2: PIEDRA, PAPEL O TIJERA",
        (10, 450),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 255),
        2,
    )
    cv2.putText(
        frame,
        "Presiona 'R' para que Arduino elija y ejecute.",
        (10, 480),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 255),
        2,
    )
    cv2.putText(
        frame,
        "Presiona 'M' para volver al menú.",
        (10, 510),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 255),
        2,
    )

    # Lógica de detección de tecla 'R' (Run / Random)
    if key == ord("r"):
        """if arduino and arduino.is_open:
        # Enviamos una señal simple a Arduino para que ejecute el gesto
        # Usaremos una cadena que NO tenga el formato de ángulos, ej: "PPT_RUN\n"
        senal_ppt = "PPT_RUN\n"
        arduino.write(senal_ppt.encode("utf-8"))}"""
        print(f"Señal enviada a Arduino: hola")
        cv2.putText(
            frame,
            "COMANDO PPT ENVIADO...",
            (200, 200),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (255, 0, 255),
            3,
        )


def modo_predefinidos(frame, key):
    """Lógica para el Modo 3: Gestos Predefinidos."""
    global MODO_SELECCIONADO

    cv2.putText(
        frame,
        "MODO 3: GESTOS PREDEFINIDOS",
        (10, 450),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 0, 0),
        2,
    )
    cv2.putText(
        frame,
        "Presiona 1, 2, 3, 4 para ejecutar un gesto.",
        (10, 480),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 0, 0),
        2,
    )
    cv2.putText(
        frame,
        "Presiona 'M' para volver al menú.",
        (10, 510),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 0, 0),
        2,
    )

    # Lógica de detección de teclas 1, 2, 3, 4
    if chr(key) in GESTOS_PREDEFINIDOS:
        cadena_gesto = GESTOS_PREDEFINIDOS[chr(key)]
        """if arduino and arduino.is_open:
            try:
                arduino.write(cadena_gesto.encode("utf-8"))
                print(f"Gesto Predefinido {chr(key)}: {cadena_gesto.strip()}")
                cv2.putText(
                    frame,
                    f"Gesto {chr(key)} EJECUTADO",
                    (200, 200),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 0, 255),
                    3,
                )
            except Exception as e:
                print(f"Error al enviar gesto: {e}")"""


def main():
    global MODO_SELECCIONADO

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

            hand_landmarks = None
            if results.multi_hand_landmarks:
                for hl in results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(frame, hl, mp_hands.HAND_CONNECTIONS)
                    hand_landmarks = hl  # Solo tomamos la primera mano
            else:
                hand_landmarks = None

            # --- LÓGICA DE CONTROL DE MODO EN EL FRAME ---
            if MODO_SELECCIONADO == 0:
                # MODO 0: Muestra el menú de selección
                mostrar_menu(frame)

            elif MODO_SELECCIONADO == 1:
                # MODO 1: Imitador de Gestos (Requiere hand_landmarks)
                if hand_landmarks:
                    modo_imitador(frame, hand_landmarks)
                else:
                    cv2.putText(
                        frame,
                        "MODO 1: ESPERANDO MANO...",
                        (10, 450),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 0, 255),
                        2,
                    )

            elif MODO_SELECCIONADO == 2:
                # MODO 2: Piedra, Papel o Tijera (Muestra instrucciones, ejecuta con 'R')
                # La función solo dibuja texto y espera la interacción de tecla 'R'
                modo_ppt(
                    frame, 0
                )  # El '0' es un placeholder, la lógica de tecla viene después

            elif MODO_SELECCIONADO == 3:
                # MODO 3: Gestos Predefinidos (Muestra instrucciones, ejecuta con 1-4)
                # La función solo dibuja texto y espera la interacción de teclas 1-4
                modo_predefinidos(
                    frame, 0
                )  # El '0' es un placeholder, la lógica de tecla viene después

            cv2.imshow("Control de Mano Robótica", frame)

            # --- MANEJO DE ENTRADAS DE TECLADO ---
            key = cv2.waitKey(1) & 0xFF

            if key == 27:  # ESC para salir
                break

            # ... Aquí sigue la lógica de detección de teclas de modo (1, 2, 3, M) ...

            # --- LÓGICA ESPECÍFICA DE TECLAS PARA CADA MODO ---
            # ¡Aquí es donde deben correr los comandos de modo 2 y 3 al presionar una tecla!
            if MODO_SELECCIONADO == 2 and key == ord("r"):
                modo_ppt(frame, key)  # Ejecuta el comando PPT
            elif MODO_SELECCIONADO == 3 and chr(key) in ("1", "2", "3", "4"):
                modo_predefinidos(frame, key)
            if key == ord("1"):
                MODO_SELECCIONADO = 1
                print("Modo Seleccionado: 1 - Imitador de Gestos")
            elif key == ord("2"):
                MODO_SELECCIONADO = 2
                print("Modo Seleccionado: 2 - Piedra, Papel o Tijera")
            elif key == ord("3"):
                MODO_SELECCIONADO = 3
                print("Modo Seleccionado: 3 - Gestos Predefinidos")
            elif key == ord("m"):  # Tecla 'M' para volver al menú
                MODO_SELECCIONADO = 0
                print("Volviendo al Menú Principal")
            elif key == ord("m"):  # Tecla 'M' para volver al menú
                MODO_SELECCIONADO = 0

            # Lógica específica de teclas de cada modo
            if MODO_SELECCIONADO == 2:
                modo_ppt(frame, key)
            elif MODO_SELECCIONADO == 3:
                modo_predefinidos(frame, key)

    cap.release()
    cv2.destroyAllWindows()

    """if arduino and arduino.is_open:
        arduino.close()
        print("Conexión con Arduino cerrada.")"""


if __name__ == "__main__":
    main()
