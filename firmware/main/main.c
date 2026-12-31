#include <stdio.h>
#include "wifi_manager.h"

void app_main(void)
{
    ESP_ERROR_CHECK(wifi_manager_init());
    printf("Wating for WIFI\n");

    if(wifi_manager_wait_connected()!=ESP_OK)
    {
        printf("could not connecte wifi\n");
        return;
    }
    printf("Ready for UDP\n");
}
