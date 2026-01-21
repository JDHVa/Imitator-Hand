import flet as ft
import cv2
import base64
import threading
import time
import math
import serial


# --- Módulos de MediaPipe ---
import mediapipe as mp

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
    cos_theta = dot / (norm1 * norm2 + 1e-6)
    ang = math.degrees(math.acos(min(1.0, max(-1.0, cos_theta))))
    return ang


dedos_joints = {
    "Pulgar": (2, 3, 4),
    "Indice": (6, 7, 8),
    "Medio": (10, 11, 12),
    "Anular": (14, 15, 16),
    "Menique": (18, 19, 20),
}

# Esta es la lista de gestos para el modo manual que envía los ángulos completos.
GESTOS_MANUALES = [
    {
        "nombre": "Mano Abierta",
        "imagen": "Abierta",
        "comando": "P120,I0,M0,A0,E0\n",
    },
    {
        "nombre": "Mano Cerrada",
        "imagen": "Cerrada",
        "comando": "P0,I180,M180,A180,E180\n",
    },
    {"nombre": "Apuntar", "imagen": "Apuntar", "comando": "P0,I0,M180,A180,E180\n"},
    {"nombre": "Paz / Tijera", "imagen": "Paz", "comando": "P120,I0,M0,A180,E180\n"},
    {"nombre": "Rock", "imagen": "Rock", "comando": "P120,I0,M180,A180,E0\n"},
]

# --- Clases de la Interfaz Gráfica con Lógica Integrada ---


class Widgets:
    """Clase para generar componentes de Flet reutilizables."""

    @staticmethod
    def side_bar(page: ft.Page) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                [
                    ft.Text("Mano Robotica EIAO", size=24, color="white"),
                    ft.Column(
                        [
                            ft.FilledButton(
                                "Imitador",
                                width=200,
                                height=40,
                                on_click=lambda e: page.go("/imitador"),
                            ),
                            ft.FilledButton(
                                "Piedra Papel Tijera",
                                width=200,
                                height=40,
                                on_click=lambda e: page.go("/ppt"),
                            ),
                            ft.FilledButton(
                                "Modo Manual",
                                width=200,
                                height=40,
                                on_click=lambda e: page.go("/manual"),
                            ),
                        ],
                        spacing=10,
                        alignment=ft.MainAxisAlignment.START,
                    ),
                    ft.Text(
                        "Aaron Wayas\nJesus Hernández",
                        color="#C1C1C1",
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            expand=True,
            bgcolor="#1F1F1F",
            border_radius=12,
            padding=20,
        )

    @staticmethod
    def create_manual_control(app_instance, gesto: dict):
        def enviar_comando(e):
            app_instance.send_data_to_arduino(gesto["comando"])
            e.control.page.snack_bar = ft.SnackBar(
                ft.Text(f"Gesto '{gesto['nombre']}' enviado!", color="white"),
                bgcolor=ft.Colors.GREEN_700,
            )
            e.control.page.snack_bar.open = True
            e.control.page.update()

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Container(
                        content=ft.Image(
                            src=f"assets/{gesto['imagen']}.png",
                            expand=True,
                            fit=ft.ImageFit.COVER,
                        ),
                        expand=True,
                        border_radius=10,
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    ),
                    ft.Text(gesto["nombre"], size=18, color="white"),
                    ft.FilledButton(
                        "Reproducir",
                        on_click=enviar_comando,
                        style=ft.ButtonStyle(
                            color="black",
                            bgcolor="white",
                            shape=ft.RoundedRectangleBorder(radius=10),
                        ),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                spacing=10,
            ),
            bgcolor="#242424",
            padding=15,
            border_radius=10,
            width=250,
            height=350,
        )


class App:
    def __init__(self):
        self.page = None
        self.arduino = None
        self.current_mode = "imitador"
        self.show_landmarks = True
        self.cap = None
        self.camera_running = True
        self.camera_thread = None
        self.image_view = ft.Image(width=3000, height=1000, fit=ft.ImageFit.COVER)
        self.camera_container = ft.Container(
            content=self.image_view,
            expand=True,
            bgcolor="#000000",
            border_radius=8,
            alignment=ft.alignment.center,
        )

        self.contador = ft.Text("", size=30, color="white")

    def connect_arduino(self):
        try:
            ARDUINO_PORT = "COM11"  # <--- AJUSTA TU PUERTO COM AQUÍ
            BAUD_RATE = 9600
            self.arduino = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)
            time.sleep(2)
            print(f"✅ Conexión con Arduino establecida en {ARDUINO_PORT}.")
        except serial.SerialException as e:
            print(f"❌ Error al conectar con Arduino: {e}")
            self.arduino = None

    def send_data_to_arduino(self, data_string: str):
        if self.arduino and self.arduino.is_open:
            try:
                self.arduino.write(data_string.encode("utf-8"))
                print(f"Enviando: {data_string.strip()}")
            except Exception as e:
                print(f"Error al enviar datos: {e}")
        else:
            print(f"Arduino no conectado. Intento de envío: {data_string.strip()}")

    def camera_processing_loop(self):
        self.cap = cv2.VideoCapture(0)
        with mp_hands.Hands(
            static_image_mode=False, max_num_hands=1, min_detection_confidence=0.8
        ) as hands:
            while self.camera_running:
                ret, frame = self.cap.read()
                if not ret:
                    time.sleep(0.1)
                    continue

                frame = cv2.flip(frame, 1)
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = hands.process(frame_rgb)

                if results.multi_hand_landmarks:
                    hand_landmarks = results.multi_hand_landmarks[0]
                    if self.show_landmarks:
                        mp_drawing.draw_landmarks(
                            frame, hand_landmarks, mp_hands.HAND_CONNECTIONS
                        )

                    if self.current_mode == "imitador":
                        angulos_servo = {}
                        for dedo, (p1_idx, p2_idx, p3_idx) in dedos_joints.items():
                            ang_geometrico = angulo(
                                hand_landmarks.landmark[p1_idx],
                                hand_landmarks.landmark[p2_idx],
                                hand_landmarks.landmark[p3_idx],
                            )
                            ang_servo = 180 - ang_geometrico
                            es_extendido = ang_servo <= 11

                            if dedo == "Pulgar":
                                arduino_servo = 0 if es_extendido else 120
                            else:
                                arduino_servo = 0 if es_extendido else 180

                            angulos_servo[dedo] = int(arduino_servo)

                        data_string = (
                            f"P{angulos_servo.get('Pulgar', 0)},I{angulos_servo.get('Indice', 0)},"
                            f"M{angulos_servo.get('Medio', 0)},A{angulos_servo.get('Anular', 0)},"
                            f"E{angulos_servo.get('Menique', 0)}\n"
                        )
                        self.send_data_to_arduino(data_string)

                _, buffer = cv2.imencode(".jpg", frame)
                img_b64 = base64.b64encode(buffer).decode("utf-8")
                self.image_view.src_base64 = img_b64

                if self.page:
                    self.page.update()

        self.cap.release()

    def on_window_event(self, e):
        if e.data == "close":
            print("Cerrando aplicación y liberando recursos...")
            self.camera_running = False
            if self.camera_thread and self.camera_thread.is_alive():
                self.camera_thread.join()
            if self.arduino and self.arduino.is_open:
                self.arduino.close()
                print("Conexión con Arduino cerrada.")
            self.page.window_destroy()

    def start(self):
        ft.app(target=self.main)

    def main(self, page: ft.Page):
        self.page = page
        page.title = "Mano Robotica - Panel de Control"
        page.bgcolor = "#111111"
        page.window_min_height = 720
        page.window_min_width = 1280
        page.on_route_change = self.route_change
        page.on_window_event = self.on_window_event
        self.connect_arduino()
        self.camera_thread = threading.Thread(
            target=self.camera_processing_loop, daemon=True
        )
        self.camera_thread.start()
        page.go("/imitador")

    def route_change(self, route):
        app_views = {
            "/imitador": ImitatorPage.render,
            "/ppt": PptPage.render,
            "/manual": ManualPage.render,
        }
        self.page.controls.clear()
        view_renderer = app_views.get(route.route, ImitatorPage.render)
        view_renderer(self)
        self.page.update()


class ImitatorPage:
    @staticmethod
    def render(app: App):
        app.current_mode = "imitador"
        print("Cambiado a Modo Imitador")

        def toggle_landmarks(e):
            app.show_landmarks = not app.show_landmarks
            e.control.text = (
                "Ocultar Landmarks" if app.show_landmarks else "Mostrar Landmarks"
            )
            app.page.update()

        app.page.add(
            ft.Row(
                [
                    Widgets.side_bar(app.page),
                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Text("Modo Imitador", size=22, color="white"),
                                app.camera_container,
                                ft.FilledButton(
                                    (
                                        "Ocultar Landmarks"
                                        if app.show_landmarks
                                        else "Mostrar Landmarks"
                                    ),
                                    on_click=toggle_landmarks,
                                    width=200,
                                    height=40,
                                    style=ft.ButtonStyle(
                                        shape=ft.RoundedRectangleBorder(radius=8)
                                    ),
                                ),
                            ],
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        expand=5,
                        bgcolor="#1F1F1F",
                        border_radius=12,
                        padding=20,
                    ),
                ],
                expand=True,
            )
        )


class PptPage:
    @staticmethod
    def render(app: App):
        app.current_mode = "ppt"
        print("Cambiado a Modo Piedra, Papel o Tijera")

        def play_ppt(e):
            senal_ppt = "PPT_RUN\n"
            app.send_data_to_arduino(senal_ppt)
            app.page.snack_bar = ft.SnackBar(
                ft.Text("¡Comando enviado! Arduino elegirá.", color="white"),
                bgcolor=ft.Colors.BLUE_700,
            )
            app.page.snack_bar.open = True

            for i in range(3, 0, -1):
                app.contador.value = str(i)
                app.page.update()
                time.sleep(1)

            app.contador.value = "La maquina decidio"

            app.page.update()

        app.page.add(
            ft.Row(
                [
                    Widgets.side_bar(app.page),
                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Text(
                                    "Modo Piedra, Papel y Tijera",
                                    size=22,
                                    color="white",
                                ),
                                ft.Container(
                                    content=ft.Column(
                                        [
                                            ft.Text(
                                                "Presiona el botón para que la mano robótica elija una jugada al azar.\nTienes 3 segundos para elegir tu jugada al darle al boton de jugar.",
                                                size=16,
                                                color="white",
                                                text_align=ft.TextAlign.CENTER,
                                            ),
                                            ft.FilledButton(
                                                "¡JUGAR!",
                                                on_click=play_ppt,
                                                height=50,
                                                width=250,
                                                style=ft.ButtonStyle(
                                                    shape=ft.RoundedRectangleBorder(
                                                        radius=10
                                                    )
                                                ),
                                            ),
                                            app.contador,
                                        ],
                                        alignment=ft.MainAxisAlignment.CENTER,
                                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                        spacing=20,
                                    ),
                                    expand=True,
                                ),
                            ],
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        expand=5,
                        bgcolor="#1F1F1F",
                        border_radius=12,
                        padding=20,
                    ),
                ],
                expand=True,
            )
        )


class ManualPage:
    @staticmethod
    def render(app: App):
        app.current_mode = "manual"
        print("Cambiado a Modo Manual")
        controles_manuales = [
            Widgets.create_manual_control(app, gesto) for gesto in GESTOS_MANUALES
        ]
        app.page.add(
            ft.Row(
                [
                    Widgets.side_bar(app.page),
                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Text("Modo Manual", size=22, color="white"),
                                ft.Row(
                                    controls=controles_manuales,
                                    wrap=True,
                                    spacing=20,
                                    run_spacing=20,
                                    alignment=ft.MainAxisAlignment.START,
                                ),
                            ],
                            scroll=ft.ScrollMode.AUTO,
                            spacing=20,
                            expand=True,
                        ),
                        expand=5,
                        bgcolor="#1F1F1F",
                        border_radius=12,
                        padding=20,
                    ),
                ],
                expand=True,
            )
        )


if __name__ == "__main__":
    app_instance = App()
    app_instance.start()
