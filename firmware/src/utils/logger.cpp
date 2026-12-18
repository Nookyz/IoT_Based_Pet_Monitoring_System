#include "utils/logger.hpp"

#include <cstdio>

namespace petwatcher {

void Logger::log(LogLevel level, const char* tag, const char* message) noexcept {
  const char* levelName = "INFO";
  switch (level) {
  case LogLevel::Debug:
    levelName = "DEBUG";
    break;
  case LogLevel::Info:
    levelName = "INFO";
    break;
  case LogLevel::Warning:
    levelName = "WARN";
    break;
  case LogLevel::Error:
    levelName = "ERROR";
    break;
  }

  std::printf("[%s] [%s] %s\n", levelName, tag != nullptr ? tag : "PetWatcher",
              message != nullptr ? message : "");
}

} // namespace petwatcher
