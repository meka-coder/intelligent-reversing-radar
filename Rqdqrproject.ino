#include <Servo.h>

// ============================================================
// PIN CONFIGURATION
// ============================================================

const byte ECHO_PIN = 8;
const byte TRIG_PIN = 9;

const byte RED_PIN = 3;
const byte YELLOW_PIN = 4;
const byte GREEN_PIN = 5;

const byte BUZZER_PIN = 6;
const byte SERVO_PIN = 7;


// ============================================================
// OBJECTS
// ============================================================

Servo myServo;


// ============================================================
// SENSOR CONFIGURATION
// ============================================================

const unsigned long SENSOR_INTERVAL = 60; // ms

// Maximum pulse duration accepted.
// ~30 ms corresponds to roughly 5 meters.
// We only use distances below 400 cm.
const unsigned long ECHO_TIMEOUT = 30000UL;


// ============================================================
// BUZZER CONFIGURATION
// ============================================================

const unsigned int BUZZER_FREQUENCY = 350;
unsigned long durationn = 500;
unsigned long durationnn = 1500;
 // لحفظ آخر وقت تغيرت فيه حالة الجرس
int buzzerState = LOW;            // حالة الجرس الحالية (يعمل أم منطفئ)



// ============================================================
// SERIAL CONFIGURATION
// ============================================================

const unsigned long SERIAL_BAUD = 9600;


// ============================================================
// TIMERS
// ============================================================

unsigned long lastSensorReadTime = 0;


// ============================================================
// SERIAL BUFFER
// ============================================================

const byte SERIAL_BUFFER_SIZE = 32;

char serialBuffer[SERIAL_BUFFER_SIZE];
byte serialIndex = 0;


// ============================================================
// FUNCTION DECLARATIONS
// ============================================================

void readUltrasonic();
void processSerial();
void processCommand(char *command);

void setLED(byte pin, bool state);
void setServo(int angle);

void activateBuzzer();
void deactivateBuzzer();


// ============================================================
// SETUP
// ============================================================

void setup() {

  Serial.begin(SERIAL_BAUD);

  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);

  pinMode(RED_PIN, OUTPUT);
  pinMode(YELLOW_PIN, OUTPUT);
  pinMode(GREEN_PIN, OUTPUT);

  pinMode(BUZZER_PIN, OUTPUT);

  // Initial states
  digitalWrite(TRIG_PIN, LOW);

  digitalWrite(RED_PIN, LOW);
  digitalWrite(YELLOW_PIN, LOW);
  digitalWrite(GREEN_PIN, LOW);

  noTone(BUZZER_PIN);

  // Servo
  myServo.attach(SERVO_PIN);
  myServo.write(90);

  // Give Serial time to initialize.
  delay(100);

}


// ============================================================
// MAIN LOOP
// ============================================================

void loop() {

  /*
     IMPORTANT:

     There is no blocking delay here.

     The Arduino continuously:
       1. Reads sensor when its timer expires.
       2. Processes incoming Serial bytes.
  */


  // ----------------------------------------------------------
  // SENSOR TASK
  // ----------------------------------------------------------

  unsigned long currentMillis = millis();

  if (currentMillis - lastSensorReadTime >= SENSOR_INTERVAL) {

    lastSensorReadTime = currentMillis;

    readUltrasonic();
  }


  // ----------------------------------------------------------
  // SERIAL TASK
  // ----------------------------------------------------------

  processSerial();
}


// ============================================================
// ULTRASONIC SENSOR
// ============================================================

void readUltrasonic() {

  // Trigger pulse
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);

  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);

  digitalWrite(TRIG_PIN, LOW);


  // Read echo with timeout.
  unsigned long duration = pulseIn(
    ECHO_PIN,
    HIGH,
    ECHO_TIMEOUT
  );


  // ----------------------------------------------------------
  // SENSOR ERROR
  // ----------------------------------------------------------

  if (duration == 0) {

    /*
       Do NOT send "0" to Python.

       Zero means no valid measurement.
       Python will detect the absence of valid data
       using its sensor timeout mechanism.
    */

    return;
  }


  // ----------------------------------------------------------
  // CALCULATE DISTANCE
  // ----------------------------------------------------------

  unsigned long distance = duration / 58;


  // ----------------------------------------------------------
  // VALID RANGE
  // ----------------------------------------------------------

  if (distance > 0 && distance <= 400) {

    Serial.println(distance);
  }
}


// ============================================================
// NON-BLOCKING SERIAL READER
// ============================================================

void processSerial() {

  while (Serial.available() > 0) {

    char incomingByte = Serial.read();


    // --------------------------------------------------------
    // END OF COMMAND
    // --------------------------------------------------------

    if (incomingByte == '\n' ||
        incomingByte == '\r') {

      if (serialIndex > 0) {

        serialBuffer[serialIndex] = '\0';

        processCommand(serialBuffer);

        serialIndex = 0;
      }

      continue;
    }


    // --------------------------------------------------------
    // ADD CHARACTER TO BUFFER
    // --------------------------------------------------------

    if (serialIndex < SERIAL_BUFFER_SIZE - 1) {

      serialBuffer[serialIndex] = incomingByte;

      serialIndex++;
    }


    // --------------------------------------------------------
    // BUFFER OVERFLOW PROTECTION
    // --------------------------------------------------------

    else {

      serialIndex = 0;
    }
  }
}


// ============================================================
// COMMAND PROCESSOR
// ============================================================

void processCommand(char *command) {

  if (command == nullptr) {
    return;
  }


  char device = command[0];


  // ----------------------------------------------------------
  // Extract numeric value
  // ----------------------------------------------------------

  int value = 0;

  char *numberPart = command + 1;


  // Manual numeric parser
  // Avoids Arduino String class.

  bool validNumber = true;

  if (*numberPart == '\0') {
    validNumber = false;
  }


  while (*numberPart != '\0') {

    if (*numberPart < '0' ||
        *numberPart > '9') {

      validNumber = false;
      break;
    }

    value = value * 10 + (*numberPart - '0');

    numberPart++;
  }


  if (!validNumber) {
    return;
  }


  // ==========================================================
  // SERVO
  // ==========================================================

  if (device == 'S') {

    value = constrain(value, 0, 180);

    setServo(value);
  }


  // ==========================================================
  // RED LED
  // ==========================================================

  else if (device == 'R') {

    if (value == 0) {
      setLED(RED_PIN, false);
    }

    else {
      setLED(RED_PIN, true);
    }
  }


  // ==========================================================
  // YELLOW LED
  // ==========================================================

  else if (device == 'Y') {

    if (value == 0) {
      setLED(YELLOW_PIN, false);
    }

    else {
      setLED(YELLOW_PIN, true);
    }
  }


  // ==========================================================
  // GREEN LED
  // ==========================================================

  else if (device == 'G') {

    if (value == 0) {
      setLED(GREEN_PIN, false);
    }

    else {
      setLED(GREEN_PIN, true);
    }
  }


  // ==========================================================
  // BUZZER
  // ==========================================================
    /*else if (device == 'B') {
    
    // الحالة 1: صوت مستمر
     if (value == 1) {
      activateBuzzer();
     }
     
    // الحالة 2 أو 3: صوت متقطع (بسرعة أو ببطء)
     else if (value == 2 || value == 3) {
      // تحديد سرعة التقطيع: إذا كان 2 فالسرعة 150ms (سريع)، وإذا كان 3 فالسرعة 600ms (بطيء)
      int blinkInterval = (value == 2) ? 150 : 600;
      
      unsigned long currentMillis = millis();
      
      // فحص هل حان وقت تغيير حالة الجرس (تشغيل/إطفاء)؟
      if (currentMillis - lastBuzzerTime >= blinkInterval) {
        lastBuzzerTime = currentMillis; // تحديث الوقت
        
        // عكس حالة الجرس
        if (buzzerState == LOW) {
          buzzerState = HIGH;
          activateBuzzer();
        } else {
          buzzerState = LOW;
          deactivateBuzzer();
        }
      }
    }
    
    // أي حالة أخرى (مثل value == 0): إطفاء الجرس تماماً
     else {
      deactivateBuzzer();
      buzzerState = LOW; // إعادة تهيئة الحالة
    }
  }*/

  else if (device == 'B') {

    if (value == 1) {
      
      activateBuzzer();
    }

    else if (value == 2 ) { 
        activateBuzzerr();
    }
    else if (value == 3) { 
        activateBuzzerrr();
        
    }
    else {
      deactivateBuzzer();
    }
  }
}


// ============================================================
// LED CONTROL
// ============================================================

void setLED(byte pin, bool state) {

  digitalWrite(
    pin,
    state ? HIGH : LOW
  );
}


// ============================================================
// SERVO CONTROL
// ============================================================

void setServo(int angle) {

  angle = constrain(angle, 0, 180);

  myServo.write(angle);
}


// ============================================================
// BUZZER ON
// ============================================================

void activateBuzzer() {

  tone(
    BUZZER_PIN,
    BUZZER_FREQUENCY
  );
}

void activateBuzzerr() {

  tone(
    BUZZER_PIN,
    BUZZER_FREQUENCY,
    durationn
  );
}

void activateBuzzerrr() {

  tone(
    BUZZER_PIN,
    BUZZER_FREQUENCY,
    durationnn
  );
}

// ============================================================
// BUZZER OFF
// ============================================================

void deactivateBuzzer() {

  noTone(BUZZER_PIN);
} 