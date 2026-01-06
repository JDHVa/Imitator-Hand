import time

try:
    import serial
except ImportError as e:
    print("No se ha importado serial")
    serial = None


def init_arduino(port: str = "COM5"):
    try:
        arduino = serial.Serial(port, 9600, timeout=1)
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
