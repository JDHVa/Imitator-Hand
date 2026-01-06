// Incluimos la librería para controlar servomotores 
#include <Servo.h>

// Creamos un objeto 'Servo' para cada dedo
Servo servoPulgar;
Servo servoIndice;
Servo servoMedio;
Servo servoAnular;
Servo servoMenique;

// Estructura para almacenar las posiciones de los gestos
struct Gesto {
  int p, i, m, a, e;
};

// Definición de las posiciones de los gestos de Piedra, Papel, Tijera
const Gesto GESTOS_PPT[] = {
  // Piedra: Todos cerrados (0 grados)
  {0, 0, 0, 0, 0},
  // Papel: Todos abiertos (180 grados)
  {120, 180, 180, 180, 180}, // Usamos 120 para el pulgar, 180 para el resto (según tu lógica de Python)
  // Tijera: Indice y Medio abiertos, resto cerrado
  {0, 180, 180, 0, 0}
};

void setup() {
  Serial.begin(9600);
  Serial.println("Arduino listo para recibir comandos...");
  
  // Inicializamos la semilla para la función random()
  // Usamos un pin analógico flotante para una semilla más aleatoria
  randomSeed(analogRead(A0));

  servoPulgar.attach(2);
  servoIndice.attach(3);
  servoMedio.attach(4);
  servoAnular.attach(11);
  servoMenique.attach(12);

  // Posición inicial: Mano abierta
  servoPulgar.write(120);
  servoIndice.write(180);
  servoMedio.write(180);
  servoAnular.write(180);
  servoMenique.write(180);
}

void loop() {
  if (Serial.available() > 0) {
    String data = Serial.readStringUntil('\n');

    // --- LÓGICA MODO PIEDRA, PAPEL O TIJERA ---
    if (data.equals("PPT_RUN")) {
      ejecutarPPT();
      return; // Salimos del loop después de ejecutar el gesto PPT
    }

    // --- LÓGICA MODO IMITADOR / GESTOS PREDEFINIDOS (Ángulos) ---
    // Si no es la señal PPT_RUN, asumimos que es una cadena de ángulos
    moverServo(data, 'P', servoPulgar);
    moverServo(data, 'I', servoIndice);
    moverServo(data, 'M', servoMedio);
    moverServo(data, 'A', servoAnular);
    moverServo(data, 'E', servoMenique);
  }
}

// Función que se encarga de buscar el caracter (dedo) y mover el servo asociado
void moverServo(String data, char identificador, Servo& servo) {
  int index = data.indexOf(identificador);

  if (index != -1) {
    String sub = data.substring(index + 1);
    
    int comaIndex = sub.indexOf(',');
    
    if (comaIndex != -1) {
      sub = sub.substring(0, comaIndex);
    }
    
    int angulo = sub.toInt();
    
    angulo = constrain(angulo, 0, 180); 
    
    servo.write(angulo);
  }
}

// NUEVA FUNCIÓN: Ejecuta un gesto aleatorio de Piedra, Papel o Tijera
void ejecutarPPT() {
  // Genera un número aleatorio entre 0 y 2
  int indiceGesto = random(0, 3); // random(min, max) -> [min, max-1]
  Gesto gesto = GESTOS_PPT[indiceGesto];

  // Ejecuta el movimiento
  servoPulgar.write(gesto.p);
  servoIndice.write(gesto.i);
  servoMedio.write(gesto.m);
  servoAnular.write(gesto.a);
  servoMenique.write(gesto.e);
  
  // Opcional: imprimir el gesto que se hizo
  if (indiceGesto == 0) Serial.println("Gesto: Piedra");
  else if (indiceGesto == 1) Serial.println("Gesto: Papel");
  else Serial.println("Gesto: Tijera");

  delay(1000); // Mantiene el gesto por 1 segundo
}