#pragma once

namespace petwatcher {

enum class LogLevel { Debug, Info, Warning, Error };

class Logger {
public:
    static void log(LogLevel level, const char* tag, const char* message) noexcept;
};

}  // namespace petwatcher
