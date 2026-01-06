#include <Servo.h>

// Servos
Servo servoPulgar, servoIndice, servoMedio, servoAnular, servoMenique;

// Gestos predeterminados (puedes ajustar ángulos)
int gestosPred[3][5] = {
  {0, 180, 180, 0, 0},   // Gesto 1
  {180, 0, 0, 180, 180}, // Gesto 2
  {90, 90, 90, 90, 90}   // Gesto 3
};

void setup() {
  Serial.begin(9600);

  servoPulgar.attach(2);
  servoIndice.attach(3);
  servoMedio.attach(4);
  servoAnular.attach(11);
  servoMenique.attach(12);

  // Mano abierta al inicio
  servoPulgar.write(0);
  servoIndice.write(0);
  servoMedio.write(0);
  servoAnular.write(0);
  servoMenique.write(0);

  randomSeed(analogRead(0));
}

void moverPPTOpcion(int opcion) {
  // 0 = Piedra, 1 = Papel, 2 = Tijera
  if (opcion == 0) { // Piedra
    servoPulgar.write(0);
    servoIndice.write(0);
    servoMedio.write(0);
    servoAnular.write(0);
    servoMenique.write(0);
  } else if (opcion == 1) { // Papel
    servoPulgar.write(180);
    servoIndice.write(180);
    servoMedio.write(180);
    servoAnular.write(180);
    servoMenique.write(180);
  } else if (opcion == 2) { // Tijera
    servoPulgar.write(0);
    servoIndice.write(180);
    servoMedio.write(180);
    servoAnular.write(0);
    servoMenique.write(0);
  }
}

void moverGesto(int gesto) {
  if (gesto < 0 || gesto > 2) return;
  servoPulgar.write(gestosPred[gesto][0]);
  servoIndice.write(gestosPred[gesto][1]);
  servoMedio.write(gestosPred[gesto][2]);
  servoAnular.write(gestosPred[gesto][3]);
  servoMenique.write(gestosPred[gesto][4]);
}

void procesarAngulos(String data) {
  // Pulgar (P)
  int p_index = data.indexOf('P');
  if (p_index != -1) servoPulgar.write(data.substring(p_index + 1).toInt());

  // Indice (I)
  int i_index = data.indexOf('I');
  if (i_index != -1) servoIndice.write(data.substring(i_index + 1).toInt());

  // Medio (M)
  int m_index = data.indexOf('M');
  if (m_index != -1) servoMedio.write(data.substring(m_index + 1).toInt());

  // Anular (A)
  int a_index = data.indexOf('A');
  if (a_index != -1) servoAnular.write(data.substring(a_index + 1).toInt());

  // Meñique (E)
  int e_index = data.indexOf('E');
  if (e_index != -1) servoMenique.write(data.substring(e_index + 1).toInt());
}

void loop() {
  if (Serial.available() > 0) {
    String data = Serial.readStringUntil('\n');

    if (data == "START") {            // Piedra Papel Tijera
      int opcion = random(0, 3);
      moverPPTOpcion(opcion);
      Serial.println(opcion);          // Enviar de vuelta a Python el gesto elegido
    } else if (data.startsWith("G")) { // Gestos predefinidos
      int gesto = data.substring(1).toInt();
      moverGesto(gesto);
    } else {                           // Datos de ángulos de la mano
      procesarAngulos(data);
    }
  }
}
