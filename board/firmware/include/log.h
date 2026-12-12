#pragma once

#include <stdint.h>

// Log levels (compile-time threshold via RM_LOG_LEVEL in platformio.ini)
//   0 = ERROR, 1 = WARN, 2 = INFO (default), 3 = DEBUG
#ifndef RM_LOG_LEVEL
#define RM_LOG_LEVEL 2
#endif

void     logInit();
void     logWrite(uint8_t level, const char* tag, const char* fmt, ...);
uint32_t logDroppedCount();

#if RM_LOG_LEVEL >= 0
#define LOG_ERROR(tag, ...) logWrite(0, tag, __VA_ARGS__)
#else
#define LOG_ERROR(tag, ...) ((void)0)
#endif

#if RM_LOG_LEVEL >= 1
#define LOG_WARN(tag, ...) logWrite(1, tag, __VA_ARGS__)
#else
#define LOG_WARN(tag, ...) ((void)0)
#endif

#if RM_LOG_LEVEL >= 2
#define LOG_INFO(tag, ...) logWrite(2, tag, __VA_ARGS__)
#else
#define LOG_INFO(tag, ...) ((void)0)
#endif

#if RM_LOG_LEVEL >= 3
#define LOG_DEBUG(tag, ...) logWrite(3, tag, __VA_ARGS__)
#else
#define LOG_DEBUG(tag, ...) ((void)0)
#endif
