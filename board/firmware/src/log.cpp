#include <Arduino.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include "log.h"

namespace {

constexpr uint32_t kBaud = 115200;
const char* const kLevelNames[] = {"ERROR", "WARN", "INFO", "DEBUG"};

// Lines produced before a host opens the serial port are kept and flushed on attach,
// so early-boot diagnostics (joystick centre, GATT ready) are not lost.
constexpr uint8_t kPendingLines = 12;
constexpr size_t  kLineLen      = 200;
char    g_pending[kPendingLines][kLineLen];
uint8_t g_pendingCount = 0;

uint32_t g_dropped = 0;

void writeLine(const char* line, size_t n) {
  // Drop (and count) instead of blocking when no host is reading, so logging never stalls the HID loop.
  if (Serial.availableForWrite() < static_cast<int>(n)) {
    ++g_dropped;
    return;
  }
  Serial.write(reinterpret_cast<const uint8_t*>(line), n);
}

void flushPending() {
  for (uint8_t i = 0; i < g_pendingCount; ++i) {
    writeLine(g_pending[i], strlen(g_pending[i]));
  }
  g_pendingCount = 0;
}

}  // namespace

void logInit() {
  Serial.begin(kBaud);
}

uint32_t logDroppedCount() {
  return g_dropped;
}

// Output is "[<ms>] <LEVEL> <tag>: <message>\n".
void logWrite(uint8_t level, const char* tag, const char* fmt, ...) {
  char msg[160];
  va_list args;
  va_start(args, fmt);
  vsnprintf(msg, sizeof(msg), fmt, args);
  va_end(args);

  char line[kLineLen];
  int n = snprintf(line, sizeof(line), "[%lu] %s %s: %s\n",
                   static_cast<unsigned long>(millis()), kLevelNames[level], tag, msg);
  if (n <= 0) {
    return;
  }
  if (n >= static_cast<int>(sizeof(line))) {
    n = static_cast<int>(sizeof(line)) - 1;  // truncated but still newline-terminated
    line[n - 1] = '\n';
  }

  if (!Serial) {
    if (g_pendingCount < kPendingLines) {
      memcpy(g_pending[g_pendingCount], line, static_cast<size_t>(n));
      g_pending[g_pendingCount][n] = '\0';
      ++g_pendingCount;
    } else {
      ++g_dropped;
    }
    return;
  }

  if (g_pendingCount > 0) {
    flushPending();
  }
  writeLine(line, static_cast<size_t>(n));
}
