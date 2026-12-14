#include "utils/logger.hpp"

#include <cstdio>

namespace petwatcher
{

    void Logger::log(LogLevel level, const char *tag, const char *message) noexcept
    {
        const char *level_name = "INFO";
        switch (level)
        {
        case LogLevel::Debug:
            level_name = "DEBUG";
            break;
        case LogLevel::Info:
            level_name = "INFO";
            break;
        case LogLevel::Warning:
            level_name = "WARN";
            break;
        case LogLevel::Error:
            level_name = "ERROR";
            break;
        }

        std::printf("[%s] [%s] %s\n",
                    level_name,
                    tag != nullptr ? tag : "PetWatcher",
                    message != nullptr ? message : "");
    }

} // namespace petwatcher
