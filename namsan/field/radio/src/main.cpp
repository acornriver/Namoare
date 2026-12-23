#include <cstdio>
#include <cstring>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <esp_timer.h>
#include <esp_event.h>
#include <esp_netif.h>
#include <nvs_flash.h>

#include <esp_now.h>
#include <esp_wifi.h>
#ifdef WITH_FAN
#include "fan.hpp"
#endif
// ESP-IDF 5.x. Bench test only. Fan and audio run only in the fan11 build.
struct Frame { uint8_t magic, id, beacon, seq; };
struct Reading { Frame frame; int rssi; };
QueueHandle_t readings;
uint8_t broadcast[6] = {255,255,255,255,255,255};
void receive(const esp_now_recv_info_t* info,const uint8_t* data,int length){
  if(!info || !info->rx_ctrl || length!=sizeof(Frame)) return;
  Reading r{};
  memcpy(&r.frame,data,sizeof(Frame));
  if(r.frame.magic!=0xa7 || r.frame.id==NODE_ID) return;
  r.rssi=info->rx_ctrl->rssi;
  xQueueSend(readings,&r,0);
}
extern "C" void app_main(){
#ifdef WITH_FAN
  amp_mute();
#endif
  setvbuf(stdout,nullptr,_IONBF,0);
  ESP_ERROR_CHECK(nvs_flash_init());
  ESP_ERROR_CHECK(esp_netif_init());
  ESP_ERROR_CHECK(esp_event_loop_create_default());
  wifi_init_config_t cfg=WIFI_INIT_CONFIG_DEFAULT();
  ESP_ERROR_CHECK(esp_wifi_init(&cfg));
  ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
  ESP_ERROR_CHECK(esp_wifi_start());
  readings=xQueueCreate(32,sizeof(Reading));
  if(!readings) abort();
  ESP_ERROR_CHECK(esp_wifi_set_channel(1,WIFI_SECOND_CHAN_NONE));
  ESP_ERROR_CHECK(esp_now_init());
  esp_now_peer_info_t peer{};
  memcpy(peer.peer_addr,broadcast,6);
  peer.channel=1;
  ESP_ERROR_CHECK(esp_now_add_peer(&peer));
  ESP_ERROR_CHECK(esp_now_register_recv_cb(receive));
#ifdef WITH_FAN
  fan_start();
#endif
  Frame f{0xa7,NODE_ID,IS_BEACON,0};
  int64_t last=0;
  while(true){
    Reading r;
    if(xQueueReceive(readings,&r,pdMS_TO_TICKS(10))==pdTRUE){
      printf("%lld,%d,%d,%d,%d,%d\n",(long long)(esp_timer_get_time()/1000),NODE_ID,r.frame.id,r.frame.beacon,r.frame.seq,r.rssi);
#ifdef WITH_FAN
      if(r.frame.beacon && r.frame.id==1) scene.hear(r.rssi,esp_timer_get_time()/1000);
#endif
    }
    int64_t now=esp_timer_get_time()/1000;
#ifdef WITH_FAN
    fan_tick(now);
#endif
    if(IS_BEACON && now-last>=100+NODE_ID*2){
      last=now;
      if(esp_now_send(broadcast,reinterpret_cast<uint8_t*>(&f),sizeof(f))==ESP_OK) ++f.seq;
    }
  }
}

