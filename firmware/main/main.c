#include <stdio.h>
#include "nvs_flash.h"
#include "esp_netif.h"
#include "esp_event.h"
#include "esp_wifi.h"
#include "wifi_credentials.h"

static void event_handler(
    void *arg,
    esp_event_base_t event_base,
    int32_t event_id,
    void *event_data)
{
    if (event_base == WIFI_EVENT && event_id == WIFI_EVENT_STA_START)
    {
        printf("WIFI started\n");
    }
    else if (event_base == WIFI_EVENT && event_id == WIFI_EVENT_STA_CONNECTED)
    {
        printf("WIFI connected\n");
    }
    else if (event_base == WIFI_EVENT && event_id == WIFI_EVENT_STA_DISCONNECTED)
    {
        printf("WIFI disconnected\n");
    }
    else if (event_base == IP_EVENT && event_id == IP_EVENT_STA_GOT_IP)
    {
        ip_event_got_ip_t *event = (ip_event_got_ip_t *)event_data;
        printf("ip:" IPSTR "\n", IP2STR(&event->ip_info.ip));
    }
    else if (event_base == IP_EVENT && event_id == IP_EVENT_STA_LOST_IP)
    {
        printf("lost ip\n");
    }
}

void app_main(void)
{
    esp_err_t ret;
    ret = nvs_flash_init();
    if (ret != ESP_OK)
    {
        printf("%d\n",ret);
        return;
    }
    printf("NVS initialized\n");

    ret = esp_netif_init();
    if (ret != ESP_OK)
    {
        printf("%d\n",ret);
        return;
    }
    printf("lwIP initialized\n");

    ret = esp_event_loop_create_default();
    if (ret != ESP_OK)
    {
        printf("%d\n",ret);
        return;
    }
    printf("event created\n");

    esp_netif_t *sta_netif = esp_netif_create_default_wifi_sta();
    printf("STA interface: %s\n", esp_netif_get_ifkey(sta_netif));
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ret = esp_wifi_init(&cfg);
    if (ret != ESP_OK)
    {
        printf("%d\n",ret);
        return;
    }
    printf("WIFI initialized\n");

    esp_event_handler_instance_t wifi_instance;
    ret = esp_event_handler_instance_register(
        WIFI_EVENT,
        ESP_EVENT_ANY_ID,
        event_handler,
        NULL,
        &wifi_instance
    );
    if (ret != ESP_OK)
    {
        printf("%s\n", esp_err_to_name(ret));
        return;
    }
    esp_event_handler_instance_t ip_instance;
    ret = esp_event_handler_instance_register(
        IP_EVENT,
        ESP_EVENT_ANY_ID,
        event_handler,
        NULL,
        &ip_instance
    );
    if (ret != ESP_OK)
    {
        printf("%s\n", esp_err_to_name(ret));
        return;
    }

    ret = esp_wifi_set_mode(WIFI_MODE_STA);
    if (ret != ESP_OK)
    {
        printf("%s\n", esp_err_to_name(ret));
        return;
    }

    wifi_config_t wifi_config = {
        .sta = {
            .ssid = WIFI_SSID,
            .password = WIFI_PASSWORD,
        }
    };
    ret = esp_wifi_set_config(WIFI_IF_STA, &wifi_config);
    if (ret != ESP_OK)
    {
        printf("%s\n", esp_err_to_name(ret));
        return;
    }
    esp_wifi_start();
    esp_wifi_connect();
}
