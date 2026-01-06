# import cv2
import flet as ft
import threading

# import arduino

# arduino = arduino.init_arduino("COM5")

route_page = "/ppt"


def select_mode_espejo(e):
    print("Espejo")


def select_mode_ppt(e):
    print("Piedra, Papel y Tijera")


def show_landmarks_click(e):
    print("Show landmarks")


def goto(page: ft.Page, route: str):
    global route_page
    route_page = route
    page.update()


def main(page: ft.Page):
    page.title = "Mano Robotica - Aniversario EIAO"
    page.bgcolor = "#111111"
    page.window.bgcolor = "#111111"
    page.window.min_height = 650
    page.window.min_width = 1000

    # cap = cv2.VideoCapture(0)
    # cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    # cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    camera_view = ft.Image(width=640, height=480)

    title = ft.Text(
        "Mano Robotica EIAO",
        weight=ft.FontWeight.W_400,
        size=22,
    )
    espejo_button = ft.FilledButton(
        "Espejo", width=200, height=40, on_click=lambda e: select_mode_espejo(e)
    )
    ppt_button = ft.FilledButton(
        "Piedra Papel Tijera",
        width=200,
        height=40,
        on_click=lambda e: select_mode_ppt(e),
    )

    show_landmarks = ft.FilledButton(
        "Mostrar landmark",
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6)),
        on_click=lambda e: show_landmarks_click(e),
    )

    names = ft.Text("Aaron Wayas\nJesus Hernández", color="#C1C1C1")

    main_container = ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Column(
                        [ft.Column([title, espejo_button, ppt_button]), names],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    expand=True,
                    bgcolor="#1F1F1F",
                    border_radius=12,
                    padding=20,
                ),
                ft.Container(
                    content=ft.Column(
                        [
                            camera_view,
                            ft.Row([show_landmarks]),
                        ]
                    ),
                    expand=5,
                    bgcolor="#1F1F1F",
                    border_radius=12,
                    padding=20,
                ),
            ],
            expand=True,
        ),
        expand=True,
    )

    AniversarioApp.build(page)

    # thread = threading.Thread(
    #  target=opencv.update_camera(cap, camera_view, page, arduino), daemon=True
    # )
    # thread.start()


def home(page: ft.Page) -> ft.View:
    return ft.View("/home"[ft.Text("Home")])


class AniversarioApp:
    @classmethod
    def build(page: ft.Page, route="/home"):
        def routing(route):
            page.views.clear()

            routes = {"/home": home}
            view_builder = routes.get(page.route, home)
            page.views.append(view_builder(page))
            page.update()

        page.on_route_change = routing
        page.go(route)


ft.app(main)
