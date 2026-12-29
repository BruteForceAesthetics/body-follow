#include <stdio.h>
#include "driver/rmt_rx.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

static bool rx_done_callback(
rmt_channel_handle_t channel,
const rmt_rx_done_event_data_t *edata,
void *user_ctx)
{
    QueueHandle_t queue = (QueueHandle_t)user_ctx;
    BaseType_t high_task_woken = pdFALSE;
    xQueueSendFromISR(queue, edata, &high_task_woken);
    return high_task_woken == pdTRUE;
}

void app_main(void)
{
    rmt_rx_channel_config_t rx_config = {0};
    rx_config.gpio_num = GPIO_NUM_1;
    rx_config.clk_src = RMT_CLK_SRC_DEFAULT;
    rx_config.resolution_hz = 1000000;
    rx_config.mem_block_symbols = 64;

    rmt_channel_handle_t rx_channel = NULL;
    if (ESP_OK != rmt_new_rx_channel(&rx_config, &rx_channel))
    {
        printf("did not create\n");
        return;
    }
    printf("RMT RX created\n"); //创建通道

    QueueHandle_t rx_queue = xQueueCreate(1, sizeof(rmt_rx_done_event_data_t));
    if (rx_queue == NULL)
    {
        printf("Queue did not create\n");
        return;
    } //创建队列，方便快速接收红外数据，不影响主程序使用cpu

    rmt_rx_event_callbacks_t callbacks = {0};
    callbacks.on_recv_done = rx_done_callback;
    esp_err_t ret = rmt_rx_register_event_callbacks(rx_channel,&callbacks,rx_queue);
    if (ret != ESP_OK)
    {
        printf("failed: %d\n", ret);
        return;
    }
    printf("RMT RX callback registered\n");

    ret = rmt_enable(rx_channel);
    if (ret != ESP_OK)
    {
        printf("Enable failed: %d\n", ret);
        return;
    }
    printf("RMT RX enabled\n");

    rmt_receive_config_t receive_config = {0};
    receive_config.signal_range_min_ns = 1250;
    receive_config.signal_range_max_ns = 12000000;
    static rmt_symbol_word_t raw_symbols[128];

    ret = rmt_receive(rx_channel, raw_symbols, sizeof(raw_symbols), &receive_config);
    if (ret != ESP_OK)
    {
        printf("failed: %d\n", ret);
        return;
    }
    printf("Waiting for IR signal...\n"); // 等待红外信号

    rmt_rx_done_event_data_t rx_data;
    if (xQueueReceive(rx_queue, &rx_data, portMAX_DELAY) != pdTRUE)
    {
        printf("did not data\n");
        return;
    }
    printf("%zu\n",rx_data.num_symbols);
}