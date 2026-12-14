#include "app/app.hpp"

#ifdef ESP_PLATFORM
extern "C" void app_main()
{
    petwatcher::app::run();
}
#endif
