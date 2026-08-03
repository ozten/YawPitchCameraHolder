// Two servos on an ESP32 using the ESP32Servo library (Kevin Harrington).
// Cycles both: 0 deg -> hold 5s -> 90 deg -> hold 5s -> repeat.

#include <ESP32Servo.h>

const int SERVO_A_PIN = 7;
const int SERVO_B_PIN = 21;

// Typical hobby-servo pulse range in microseconds.
// Adjust if your servo's datasheet differs (some are 1000-2000).
const int MIN_US = 500;
const int MAX_US = 2400;

const unsigned long HOLD_MS = 5000;

Servo bottomServo;
Servo topServo;

void setup() {
  Serial.begin(115200);

  // Reserve LEDC timers for servo PWM before attaching.
  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);

  bottomServo.setPeriodHertz(50);  // standard analog servo: 50 Hz
  topServo.setPeriodHertz(50);

  bottomServo.attach(SERVO_A_PIN, MIN_US, MAX_US);
  topServo.attach(SERVO_B_PIN, MIN_US, MAX_US);

  Serial.println("Servos attached. 7 21");
}

void loop() {

  topServo.write(0);
  delay(HOLD_MS);

  bottomServo.write(90);
  topServo.write(90);
  Serial.println("0 deg");
  delay(HOLD_MS);

  //bottomServo.write(180);
  topServo.write(180);
  Serial.println("90 deg");
  delay(HOLD_MS);
}