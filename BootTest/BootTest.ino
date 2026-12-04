// Hello world / boot test for the XIAO ESP32C3.
// The full pan/tilt sketch is TiltShiftPan/TiltShiftPan.ino.
//
// No WiFi, no servos. Prints the reset reason once, then an uptime line
// every second. If this runs for minutes without rebooting, the board and
// flash are fine and the earlier watchdog resets came from the wiring/power
// or the full sketch.

#include <esp_system.h>

const int SERVO_A_PIN = 5;   // YAW signal
const int SERVO_B_PIN = 6;  // PITCH signal

const char *resetReasonName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON:   return "power-on";
    case ESP_RST_EXT:       return "external pin";
    case ESP_RST_SW:        return "software";
    case ESP_RST_PANIC:     return "panic/exception";
    case ESP_RST_INT_WDT:   return "interrupt watchdog";
    case ESP_RST_TASK_WDT:  return "task watchdog";
    case ESP_RST_WDT:       return "other watchdog";
    case ESP_RST_DEEPSLEEP: return "deep sleep";
    case ESP_RST_BROWNOUT:  return "brownout";
    case ESP_RST_SDIO:      return "SDIO";
    default:                return "unknown";
  }
}

void setup() {
  // Hold servo signal lines low so a connected servo can't twitch on a
  // floating input.
  pinMode(SERVO_A_PIN, OUTPUT);
  digitalWrite(SERVO_A_PIN, LOW);
  pinMode(SERVO_B_PIN, OUTPUT);
  digitalWrite(SERVO_B_PIN, LOW);

  Serial.begin(115200);
  unsigned long start = millis();
  while (!Serial && millis() - start < 3000) {
    delay(10);  // give USB serial a moment to attach
  }

  Serial.println();
  Serial.println("Hello, world! XIAO ESP32C3 is alive.");
  Serial.print("Reset reason: ");
  Serial.println(resetReasonName(esp_reset_reason()));
  Serial.print("Chip: ");
  Serial.print(ESP.getChipModel());
  Serial.print(" rev ");
  Serial.print(ESP.getChipRevision());
  Serial.print(", flash ");
  Serial.print(ESP.getFlashChipSize() / (1024 * 1024));
  Serial.println(" MB");
}

void loop() {
  static unsigned long lastMs = 0;
  unsigned long now = millis();
  if (now - lastMs >= 1000) {
    lastMs = now;
    Serial.print("[hello] up=");
    Serial.print(now / 1000);
    Serial.print("s heap=");
    Serial.println(ESP.getFreeHeap());
  }
}
