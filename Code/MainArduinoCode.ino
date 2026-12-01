// This tells the ESP32 which pin the joystick is connected to.
// We connected VRx to GPIO 34.
const int joystickPin = 34;

void setup() {

  // Start communication with the computer.
  // The number 115200 is the communication speed.
  Serial.begin(115200);

}

void loop() {

  // Read the voltage coming from the joystick.
  // The ESP32 converts that voltage into a number from about 0 to 4095.
  int joystickValue = analogRead(joystickPin);

  // Print the number to the Serial Monitor.
  Serial.println(joystickValue);

  // Wait 100 milliseconds before reading again.
  delay(100);

}