// WiFi-controlled pan/tilt camera mount on a Seeed XIAO ESP32C3.
// Bottom servo (GPIO 7) = YAW, top servo (GPIO 21) = PITCH.
// A TCP server on port 3000 accepts newline-delimited text commands
// (YAW <n>, PITCH <n>, STATUS) and the main loop smoothly lerps the
// servos toward their targets without ever calling delay().

#include <ESP32Servo.h>
#include <WiFi.h>
#include <WebServer.h>

const int SERVO_A_PIN = 7;   // bottom servo = YAW
const int SERVO_B_PIN = 21;  // top servo = PITCH

// Typical hobby-servo pulse range in microseconds.
// Adjust if your servo's datasheet differs (some are 1000-2000).
const int MIN_US = 500;
const int MAX_US = 2400;

Servo yawServo;
Servo pitchServo;

// ---- WiFi ----
#include "secrets.h"  // WIFI_SSID and WIFI_PASSWORD; copy secrets.example.h to make it
const unsigned long WIFI_CHECK_INTERVAL_MS = 5000;
unsigned long lastWifiCheckMs = 0;
uint32_t wifiFailCount = 0;  // consecutive not-connected checks

// ---- Diagnostics ----
uint32_t httpCmdCount = 0;   // valid HTTP yaw/pitch commands
uint32_t tcpCmdCount = 0;    // valid TCP YAW/PITCH commands
uint32_t httpReqCount = 0;   // all HTTP requests handled
const unsigned long HEARTBEAT_INTERVAL_MS = 5000;
unsigned long lastHeartbeatMs = 0;

// ---- TCP command server ----
const uint16_t SERVER_PORT = 3000;
WiFiServer server(SERVER_PORT);
WiFiClient client;

const size_t LINE_BUF_SIZE = 32;
char lineBuf[LINE_BUF_SIZE];
size_t lineLen = 0;
bool lineOverflow = false;

// ---- HTTP API server ----
WebServer http(80);

// ---- Motion ----
const float MAX_LARP_SPEED = 60.0;  // degrees per second
const float MAX_LARP_ACCEL = 180.0;  // deg/s^2 accel/decel limit
const float SNAP_POS_EPS = 0.2;      // deg: close enough to snap to target
const float SNAP_VEL_EPS = 10.0;     // deg/s: slow enough to snap
const unsigned long MOTION_INTERVAL_MS = 20;  // ~50 Hz, matches servo period
unsigned long lastMotionMs = 0;

float currentYaw = 90.0;
float currentPitch = 90.0;
float yawVel = 0.0;
float pitchVel = 0.0;
int targetYaw = 90;
int targetPitch = 90;

// Float-accurate mapping from degrees (0-180) to microseconds (MIN_US-MAX_US).
int degToUs(float deg) {
  if (deg < 0) deg = 0;
  if (deg > 180) deg = 180;
  return (int)(MIN_US + (deg / 180.0) * (MAX_US - MIN_US) + 0.5);
}

// Accel-limited move of pos toward target. Returns true if pos changed.
bool updateAxis(float &pos, float &vel, float target, float dt) {
  if (isnan(pos) || isinf(pos) || isnan(vel) || isinf(vel)) {
    Serial.println("[motion] state corrupt, resetting");
    pos = target;
    vel = 0.0;
    return true;
  }
  float dist = target - pos;
  if (fabs(dist) <= SNAP_POS_EPS && fabs(vel) <= SNAP_VEL_EPS) {
    bool changed = (pos != target);
    pos = target;
    vel = 0.0;
    return changed;
  }
  // Fastest speed from which we can still brake to a stop at the target.
  float vAllowed = sqrt(2.0 * MAX_LARP_ACCEL * fabs(dist));
  if (vAllowed > MAX_LARP_SPEED) vAllowed = MAX_LARP_SPEED;
  float vDesired = (dist > 0) ? vAllowed : -vAllowed;
  // Slew actual velocity toward desired, limited by MAX_LARP_ACCEL.
  float dv = vDesired - vel;
  float maxDv = MAX_LARP_ACCEL * dt;
  if (dv > maxDv) dv = maxDv;
  if (dv < -maxDv) dv = -maxDv;
  vel += dv;
  pos += vel * dt;
  if (pos < 0) { pos = 0; vel = 0; }
  if (pos > 180) { pos = 180; vel = 0; }
  return true;
}

void updateMotion(float dt) {
  if (updateAxis(currentYaw, yawVel, (float)targetYaw, dt)) {
    yawServo.writeMicroseconds(degToUs(currentYaw));
  }
  if (updateAxis(currentPitch, pitchVel, (float)targetPitch, dt)) {
    pitchServo.writeMicroseconds(degToUs(currentPitch));
  }
}

void replyErr(const char *reason) {
  if (!client || !client.connected()) return;
  client.print("ERR ");
  client.print(reason);
  client.print("\n");
}

void processLine(char *line) {
  // Split off the command word at the first space.
  char *sp = strchr(line, ' ');
  char cmd[16];
  char *argStr = NULL;
  if (sp) {
    size_t cmdLen = sp - line;
    if (cmdLen >= sizeof(cmd)) cmdLen = sizeof(cmd) - 1;
    strncpy(cmd, line, cmdLen);
    cmd[cmdLen] = '\0';
    argStr = sp + 1;
  } else {
    strncpy(cmd, line, sizeof(cmd) - 1);
    cmd[sizeof(cmd) - 1] = '\0';
  }
  for (char *p = cmd; *p; p++) *p = toupper(*p);

  if (strcmp(cmd, "STATUS") == 0) {
    char msg[80];
    snprintf(msg, sizeof(msg), "YAW %.1f -> %d PITCH %.1f -> %d\n",
             currentYaw, targetYaw, currentPitch, targetPitch);
    if (client && client.connected()) client.print(msg);
    return;
  }

  if (strcmp(cmd, "YAW") == 0 || strcmp(cmd, "PITCH") == 0) {
    const char *axisName = (strcmp(cmd, "YAW") == 0) ? "yaw" : "pitch";
    if (!argStr || *argStr == '\0') {
      Serial.printf("[tcp] %s ERR missing argument\n", axisName);
      replyErr("missing argument");
      return;
    }
    char *endPtr;
    long val = strtol(argStr, &endPtr, 10);
    if (endPtr == argStr || *endPtr != '\0') {
      Serial.printf("[tcp] %s ERR non-numeric argument\n", axisName);
      replyErr("non-numeric argument");
      return;
    }
    if (val < 0 || val > 180) {
      Serial.printf("[tcp] %s ERR argument out of range\n", axisName);
      replyErr("argument out of range");
      return;
    }
    tcpCmdCount++;
    if (strcmp(cmd, "YAW") == 0) {
      targetYaw = (int)val;
      Serial.printf("[tcp] yaw deg=%d\n", targetYaw);
      char msg[24];
      snprintf(msg, sizeof(msg), "OK YAW %d\n", targetYaw);
      if (client && client.connected()) client.print(msg);
    } else {
      targetPitch = (int)val;
      Serial.printf("[tcp] pitch deg=%d\n", targetPitch);
      char msg[24];
      snprintf(msg, sizeof(msg), "OK PITCH %d\n", targetPitch);
      if (client && client.connected()) client.print(msg);
    }
    return;
  }

  replyErr("unknown command");
}

void pollClient() {
  if (!client || !client.connected()) {
    // Only look for a new connection when we don't already have one.
    WiFiClient newClient = server.available();
    if (newClient) {
      client = newClient;
      lineLen = 0;
      lineOverflow = false;
      Serial.printf("[tcp] client connected %s\n", client.remoteIP().toString().c_str());
    }
    return;
  }

  while (client.available()) {
    char c = client.read();
    if (c == '\n') {
      if (lineOverflow) {
        replyErr("line too long");
        lineOverflow = false;
      } else {
        lineBuf[lineLen] = '\0';
        if (lineLen > 0 && lineBuf[lineLen - 1] == '\r') {
          lineBuf[lineLen - 1] = '\0';
        }
        processLine(lineBuf);
      }
      lineLen = 0;
    } else if (c != '\r') {
      if (lineLen < LINE_BUF_SIZE - 1) {
        lineBuf[lineLen++] = c;
      } else {
        lineOverflow = true;  // discard extra bytes until the newline
      }
    }
  }
}

// ---- HTTP API ----

// Sends a JSON body with the CORS header every response must carry.
void sendJson(int code, const char *json) {
  http.sendHeader("Access-Control-Allow-Origin", "*");
  http.send(code, "application/json", json);
}

// Validates a "deg" query arg exactly like the TCP parser does: must be
// present, a clean integer (no trailing junk), and within 0-180. On success
// returns true and stores the value in *outVal; on failure returns false
// and stores a brief reason in *errReason.
bool parseDegArg(const char *argStr, long *outVal, const char **errReason) {
  if (!argStr || *argStr == '\0') {
    *errReason = "missing argument";
    return false;
  }
  char *endPtr;
  long val = strtol(argStr, &endPtr, 10);
  if (endPtr == argStr || *endPtr != '\0') {
    *errReason = "non-numeric argument";
    return false;
  }
  if (val < 0 || val > 180) {
    *errReason = "argument out of range";
    return false;
  }
  *outVal = val;
  return true;
}

// Shared handler for GET /yaw and GET /pitch.
void handleAxis(const char *axisName, int *targetVar) {
  httpReqCount++;
  String argStr = http.arg("deg");
  long val;
  const char *err;
  if (!parseDegArg(argStr.c_str(), &val, &err)) {
    Serial.printf("[http] %s ERR %s\n", axisName, err);
    char buf[64];
    snprintf(buf, sizeof(buf), "{\"ok\":false,\"error\":\"%s\"}", err);
    sendJson(400, buf);
    return;
  }
  *targetVar = (int)val;
  httpCmdCount++;
  Serial.printf("[http] %s deg=%ld\n", axisName, val);
  char buf[80];
  snprintf(buf, sizeof(buf), "{\"ok\":true,\"axis\":\"%s\",\"target\":%ld}",
           axisName, val);
  sendJson(200, buf);
}

void handleYaw() {
  handleAxis("yaw", &targetYaw);
}

void handlePitch() {
  handleAxis("pitch", &targetPitch);
}

void handleStatus() {
  httpReqCount++;
  char buf[128];
  snprintf(buf, sizeof(buf),
           "{\"yaw\":{\"current\":%.1f,\"target\":%d},"
           "\"pitch\":{\"current\":%.1f,\"target\":%d}}",
           currentYaw, targetYaw, currentPitch, targetPitch);
  sendJson(200, buf);
}

void handleNotFound() {
  httpReqCount++;
  sendJson(404, "{\"ok\":false,\"error\":\"not found\"}");
}

void checkWifi() {
  unsigned long now = millis();
  if (now - lastWifiCheckMs >= WIFI_CHECK_INTERVAL_MS) {
    lastWifiCheckMs = now;
    if (WiFi.status() != WL_CONNECTED) {
      wifiFailCount++;
      Serial.println("WiFi disconnected, reconnecting...");
      if (wifiFailCount >= 6) {
        WiFi.disconnect();
        WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
        Serial.println("[wifi] full reconnect");
        wifiFailCount = 0;
      } else {
        WiFi.reconnect();
      }
    } else {
      wifiFailCount = 0;
    }
  }
}

// Prints one heartbeat line every HEARTBEAT_INTERVAL_MS so the failure mode
// (if any) is visible in the Serial Monitor without polling manually.
void printHeartbeat() {
  unsigned long now = millis();
  if (now - lastHeartbeatMs >= HEARTBEAT_INTERVAL_MS) {
    lastHeartbeatMs = now;
    char buf[200];
    snprintf(buf, sizeof(buf),
             "[hb] up=%lu heap=%u minheap=%u wifi=%d rssi=%d yaw=%.1f->%d pitch=%.1f->%d att=%d%d http=%lu tcp=%lu reqs=%lu",
             now / 1000UL,
             (unsigned)ESP.getFreeHeap(),
             (unsigned)ESP.getMinFreeHeap(),
             (int)WiFi.status(),
             (int)WiFi.RSSI(),
             currentYaw, targetYaw,
             currentPitch, targetPitch,
             yawServo.attached() ? 1 : 0,
             pitchServo.attached() ? 1 : 0,
             (unsigned long)httpCmdCount,
             (unsigned long)tcpCmdCount,
             (unsigned long)httpReqCount);
    Serial.println(buf);
  }
}

// Logs WiFi connect/disconnect transitions so drops are visible without
// waiting for the next heartbeat line.
void onWiFiEvent(WiFiEvent_t event, WiFiEventInfo_t info) {
  if (event == ARDUINO_EVENT_WIFI_STA_GOT_IP) {
    Serial.print("[wifi] got IP ");
    Serial.println(WiFi.localIP());
  } else if (event == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) {
    Serial.printf("[wifi] disconnected reason=%d\n", info.wifi_sta_disconnected.reason);
  }
}

void setup() {
  Serial.begin(115200);

  // Reserve LEDC timers for servo PWM before attaching.
  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);

  yawServo.setPeriodHertz(50);  // standard analog servo: 50 Hz
  pitchServo.setPeriodHertz(50);

  // ESP32-C3's LEDC PWM hardware maxes out at 14-bit resolution. The
  // library's 10-bit default quantizes each step to ~1.9 degrees
  // (~19.5 us); bumping to 14-bit gives ~0.12 degree resolution.
  yawServo.setTimerWidth(14);
  pitchServo.setTimerWidth(14);

  yawServo.attach(SERVO_A_PIN, MIN_US, MAX_US);
  pitchServo.attach(SERVO_B_PIN, MIN_US, MAX_US);

  yawServo.write(90);
  pitchServo.write(90);
  Serial.println("Servos attached. 7 21");

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);  // modem sleep hurts HTTP latency/reliability
  WiFi.onEvent(onWiFiEvent);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(250);
    Serial.print(".");
  }
  Serial.println();
  Serial.print("Connected. IP: ");
  Serial.print(WiFi.localIP());
  Serial.print(" Port: ");
  Serial.println(SERVER_PORT);

  server.begin();

  http.on("/yaw", handleYaw);
  http.on("/pitch", handlePitch);
  http.on("/status", handleStatus);
  http.onNotFound(handleNotFound);
  http.begin();
  Serial.println("HTTP API on port 80");

  lastMotionMs = millis();
  lastWifiCheckMs = millis();
}

void loop() {
  checkWifi();
  pollClient();
  http.handleClient();
  printHeartbeat();

  unsigned long now = millis();
  if (now - lastMotionMs >= MOTION_INTERVAL_MS) {
    // Advance in exact 20 ms steps so there is one update per 50 Hz servo
    // frame (millis() and LEDC share a clock; accumulating `= now` drift
    // skips a frame every few hundred ms and the motion audibly chugs).
    lastMotionMs += MOTION_INTERVAL_MS;
    if (now - lastMotionMs >= MOTION_INTERVAL_MS) {
      // More than a full interval behind (network stall): resync rather
      // than integrating a big dt, which would lurch the servo.
      lastMotionMs = now;
    }
    updateMotion(MOTION_INTERVAL_MS / 1000.0f);
  }
}
