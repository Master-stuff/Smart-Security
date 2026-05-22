#include <Servo.h>

Servo gateServo;

// Pin configuration
const int servoPin = 9;
const int piezoPin = 6;
const int redPin = 3;
const int greenPin = 10;
const int bluePin = 11;

const int closedAngle = 70;
const int openAngle = 110;
const unsigned long openDuration = 6000;

unsigned long openTime = 0;
bool isGateOpen = false;

void setRgb(bool red, bool green, bool blue) {
  digitalWrite(redPin, red ? HIGH : LOW);
  digitalWrite(greenPin, green ? HIGH : LOW);
  digitalWrite(bluePin, blue ? HIGH : LOW);
}

void playGrantSound() {
  // Pleasant ascending chime
  const int notes[] = {523, 659, 784, 1047};
  const int noteCount = 4;

  for (int i = 0; i < noteCount; i++) {
    tone(piezoPin, notes[i], 140);
    delay(160);
  }
  noTone(piezoPin);
}

void playDenySound() {
  // Harsh alternating buzzer pattern
  for (int i = 0; i < 6; i++) {
    tone(piezoPin, 180, 90);
    delay(110);
    tone(piezoPin, 320, 90);
    delay(110);
  }
  noTone(piezoPin);
}

void setup() {
  pinMode(redPin, OUTPUT);
  pinMode(greenPin, OUTPUT);
  pinMode(bluePin, OUTPUT);
  pinMode(piezoPin, OUTPUT);

  Serial.begin(9600);
  gateServo.attach(servoPin);
  gateServo.write(closedAngle);
  setRgb(false, false, false);
}

void loop() {
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();

    if (command == "OPEN") {
      openGate();
    } else if (command == "DENY") {
      denyAccess();
    }
  }

  if (isGateOpen && (millis() - openTime >= openDuration)) {
    closeGate();
  }
}

void openGate() {
  setRgb(false, true, false);
  playGrantSound();

  if (!isGateOpen) {
    gateServo.write(openAngle);
    isGateOpen = true;
    Serial.println("GATE_OPENED");
  }
  openTime = millis();
}

void denyAccess() {
  setRgb(true, false, false);
  playDenySound();
  setRgb(false, false, false);
  Serial.println("ACCESS_DENIED");
}

void closeGate() {
  if (isGateOpen) {
    gateServo.write(closedAngle);
    isGateOpen = false;
    setRgb(false, false, false);
    Serial.println("GATE_CLOSED");
  }
}
