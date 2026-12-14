#include <Arduino.h>
#include <bluefruit.h>
#include <string.h>

#include "audio.h"
#include "audio_logic.h"
#include "audio_service.h"
#include "config.h"
#include "log.h"

namespace {

// Generated once for this project (uuid4). Do not change after the app depends on them.
constexpr char kAudioServiceUuid[] = "8ce0a4b3-3a27-4e32-97a7-31f011c3a843";
constexpr char kStatusCharUuid[]   = "64a70be0-9db0-4d27-a9c7-f63ee93e9858";
constexpr char kControlCharUuid[]  = "003d633b-3116-41cf-9697-0345e8b1935b";
constexpr char kDataCharUuid[]     = "6ac068ad-f4e9-43b9-bbe3-283225fe9f1f";

// Status value layout (12 bytes, little-endian):
//   [0]     state: 0 idle / 1 recording / 2 stored / 3 sending
//   [1]     flags: bit0 = recording available
//   [2..5]  dataBytes (ADPCM payload, excludes the 56-byte WAV header)
//   [6..9]  crc32 over the whole WAV image
//   [10..11] durationMs
constexpr uint32_t kStatusLen = 12;

// Data packet: seq (u16 LE) + flags (u8) + payload; flags bit0 = last packet.
constexpr uint32_t kDataHdrLen   = 3;
constexpr uint32_t kChunkDefault = 241;  // MTU 247 - 3 (ATT) - 3 (own header)
constexpr uint32_t kChunkFallback = 64;  // Negotiated MTU smaller: retry smaller
constexpr uint32_t kChunkMin     = 20;

BLEService        g_audioSvc(kAudioServiceUuid);
BLECharacteristic g_statusChr(kStatusCharUuid);
BLECharacteristic g_controlChr(kControlCharUuid);
BLECharacteristic g_dataChr(kDataCharUuid);

bool     g_transferActive = false;
uint32_t g_transferSeq    = 0;
uint32_t g_chunk          = kChunkDefault;
uint32_t g_txCount        = 0;
uint32_t g_txFailCount    = 0;
uint8_t  g_lastStatus[kStatusLen] = {0};
bool     g_statusInit         = false;
uint8_t  g_dataBuf[kDataHdrLen + kChunkDefault];

void putU16(uint8_t* p, uint16_t v) {
  p[0] = uint8_t(v);
  p[1] = uint8_t(v >> 8);
}
void putU32(uint8_t* p, uint32_t v) {
  p[0] = uint8_t(v);
  p[1] = uint8_t(v >> 8);
  p[2] = uint8_t(v >> 16);
  p[3] = uint8_t(v >> 24);
}

// Encode the current audio status into the Status characteristic value.
void encodeStatus(uint8_t* buf) {
  audio::AudioStatus st = audio::audioStatus();
  uint8_t state = 0;
  if (g_transferActive) {
    state = 3;  // sending
  } else if (st.phase == audio::RecPhase::Recording) {
    state = 1;
  } else if (st.hasRecording) {
    state = 2;
  }
  buf[0] = state;
  buf[1] = st.hasRecording ? 1 : 0;
  putU32(buf + 2, st.dataBytes);
  putU32(buf + 6, st.crc32);
  putU16(buf + 10, st.durationMs);
}

void startTransfer(uint32_t seq) {
  if (!audio::audioReady()) {
    LOG_WARN("aud", "transfer requested but no finalized recording");
    return;
  }
  g_transferActive = true;
  g_transferSeq    = seq;
  g_chunk          = kChunkDefault;
}

// Control characteristic writes: 0x01 GET, 0x02 DELETE, 0x03 RESEND [seq u16 LE]
void onControlWrite(uint16_t connHdl, BLECharacteristic* chr, uint8_t* data, uint16_t len) {
  (void)connHdl;
  (void)chr;
  if (len < 1) {
    return;
  }
  uint8_t cmd = data[0];
  if (cmd == 0x02) {
    audio::audioDelete();
    LOG_INFO("aud", "control: DELETE");
    return;
  }
  if (cmd == 0x01) {
    startTransfer(0);
    LOG_INFO("aud", "control: GET (transfer start seq=0)");
    return;
  }
  if (cmd == 0x03 && len >= 3) {
    uint32_t seq = data[1] | ((uint32_t)data[2] << 8);
    startTransfer(seq);
    LOG_INFO("aud", "control: RESEND seq=%lu", static_cast<unsigned long>(seq));
    return;
  }
  LOG_WARN("aud", "control: unknown cmd 0x%02x len=%u", static_cast<unsigned>(cmd),
           static_cast<unsigned>(len));
}

}  // namespace

void audioServiceInit() {
  g_audioSvc.begin();

  // Status: read + notify (value stored on write so reads return the latest state)
  g_statusChr.setProperties(CHR_PROPS_READ | CHR_PROPS_NOTIFY);
  g_statusChr.setPermission(SECMODE_OPEN, SECMODE_NO_ACCESS);
  g_statusChr.setFixedLen(kStatusLen);
  g_statusChr.begin();
  uint8_t zero[kStatusLen] = {0};
  g_statusChr.write(zero, sizeof(zero));

  // Control: write (GET / DELETE / RESEND). The write permission must be
  // open; SECMODE_NO_ACCESS here made the SoftDevice reject every client
  // write with GATT_WRITE_NOT_PERMIT (status 3).
  g_controlChr.setProperties(CHR_PROPS_WRITE);
  g_controlChr.setPermission(SECMODE_OPEN, SECMODE_OPEN);
  g_controlChr.setMaxLen(3);
  g_controlChr.setWriteCallback(onControlWrite);
  g_controlChr.begin();

  // Data: notify (seq + flags + WAV payload chunks)
  g_dataChr.setProperties(CHR_PROPS_NOTIFY);
  g_dataChr.setPermission(SECMODE_OPEN, SECMODE_NO_ACCESS);
  g_dataChr.setMaxLen(kDataHdrLen + kChunkDefault);
  g_dataChr.begin();

  LOG_INFO("aud", "audio service ready");
}

void audioServiceTick(uint32_t now) {
  (void)now;

  if (!Bluefruit.connected()) {
    g_transferActive = false;
    return;
  }

  // Status: notify only when the encoded value changes.
  uint8_t st[kStatusLen];
  encodeStatus(st);
  if (!g_statusInit || memcmp(st, g_lastStatus, kStatusLen) != 0) {
    memcpy(g_lastStatus, st, kStatusLen);
    g_statusInit = true;
    g_statusChr.write(st, kStatusLen);  // Latest value for Reads
    if (g_statusChr.notifyEnabled()) {
      g_statusChr.notify(st, kStatusLen);
    }
  }

  // Transfer: one Data packet per loop tick (~5 ms), paced by the loop.
  if (!g_transferActive) {
    return;
  }
  if (!g_dataChr.notifyEnabled()) {
    return;  // Wait for the app to subscribe to Data (CCCd)
  }

  uint32_t total = audio::audioWavSize();
  if (total == 0) {
    g_transferActive = false;  // Recording deleted mid-transfer
    LOG_WARN("aud", "transfer aborted: no recording");
    return;
  }

  uint32_t off = g_transferSeq * g_chunk;
  if (off >= total) {
    g_transferActive = false;
    return;
  }
  uint32_t plen = total - off;
  if (plen > g_chunk) {
    plen = g_chunk;
  }

  bool last = (off + plen >= total);
  putU16(g_dataBuf, static_cast<uint16_t>(g_transferSeq));
  g_dataBuf[2] = last ? 1 : 0;
  memcpy(g_dataBuf + kDataHdrLen, audio::audioWavData() + off, plen);

  if (g_dataChr.notify(g_dataBuf, kDataHdrLen + plen)) {
    ++g_txCount;
    if (last) {
      g_transferActive = false;
      LOG_INFO("aud", "transfer done: %lu packets sent", static_cast<unsigned long>(g_txCount));
    } else {
      ++g_transferSeq;
    }
  } else {
    ++g_txFailCount;
    // Negotiated MTU smaller than assumed: shrink the chunk and retry same seq.
    if (g_chunk > kChunkFallback) {
      g_chunk = kChunkFallback;
    } else if (g_chunk > kChunkMin) {
      g_chunk = kChunkMin;
    }
    LOG_WARN("aud", "data notify failed (tx=%lu fail=%lu), chunk=%u",
             static_cast<unsigned long>(g_txCount),
             static_cast<unsigned long>(g_txFailCount),
             static_cast<unsigned>(g_chunk));
  }
}

bool audioServiceBusy() {
  return g_transferActive;
}

uint32_t audioTxCount() {
  return g_txCount;
}

uint32_t audioTxFailCount() {
  return g_txFailCount;
}