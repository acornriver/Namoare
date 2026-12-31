#pragma once
// 점검용 OLED. 0.91인치 SSD1306 128x32, I2C 주소 0x3C. 시험 모드에서만 켠다.
// 배선: OLED VCC → XIAO 3V3, GND → GND, SDA → D1(GPIO2), SCL → D0(GPIO1).
// 화면이 없거나 답하지 않으면 아무것도 하지 않는다. 평소(공연) 모드에서는 화면을 깨우지 않으므로 SSD1306은 꺼진 채로 있다.
#include <cstring>
#include <driver/i2c_master.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include "screen_draw.hpp"

constexpr gpio_num_t SCREEN_SDA=GPIO_NUM_2, SCREEN_SCL=GPIO_NUM_1;   // D1 D0
static i2c_master_dev_handle_t screen_dev=nullptr;
static ScreenState screen_state;                   // 메인 루프가 채우고 화면 작업이 그린다
static portMUX_TYPE screen_lock=portMUX_INITIALIZER_UNLOCKED;
static char screen_note[17]="";
static int64_t screen_note_until=0;

static bool screen_cmd(const uint8_t* c,size_t n){
  uint8_t b[32]; if(n>sizeof(b)-1) return false;
  b[0]=0x00; memcpy(b+1,c,n);                      // 0x00: 이어지는 바이트는 명령
  return i2c_master_transmit(screen_dev,b,n+1,50)==ESP_OK;
}

static void screen_task(void*){
  static ScreenDraw d; static uint8_t page[1+SCREEN_W];
  while(true){
    ScreenState s;
    portENTER_CRITICAL(&screen_lock); s=screen_state; portEXIT_CRITICAL(&screen_lock);
    d.draw(s);
    static const uint8_t home[]={0x21,0,SCREEN_W-1,0x22,0,SCREEN_H/8-1};   // 열 0~127, 묶음 0~3
    if(screen_cmd(home,sizeof(home))){
      page[0]=0x40;                                // 0x40: 이어지는 바이트는 화면 데이터
      for(int p=0;p<SCREEN_H/8;p++){ memcpy(page+1,d.px+p*SCREEN_W,SCREEN_W); i2c_master_transmit(screen_dev,page,sizeof(page),50); }
    }
    vTaskDelay(pdMS_TO_TICKS(200));
  }
}

// 시험 모드로 켜졌을 때 한 번 부른다. 화면이 있으면 true.
static bool screen_start(int node){
  i2c_master_bus_config_t bc{};
  bc.i2c_port=I2C_NUM_0; bc.sda_io_num=SCREEN_SDA; bc.scl_io_num=SCREEN_SCL;
  bc.clk_source=I2C_CLK_SRC_DEFAULT; bc.glitch_ignore_cnt=7; bc.flags.enable_internal_pullup=true;   // 모듈에도 풀업이 있다
  i2c_master_bus_handle_t bus;
  if(i2c_new_master_bus(&bc,&bus)!=ESP_OK) return false;
  if(i2c_master_probe(bus,0x3C,50)!=ESP_OK){ i2c_del_master_bus(bus); printf("# screen: none\n"); return false; }
  i2c_device_config_t dc{}; dc.dev_addr_length=I2C_ADDR_BIT_LEN_7; dc.device_address=0x3C; dc.scl_speed_hz=400000;
  if(i2c_master_bus_add_device(bus,&dc,&screen_dev)!=ESP_OK) return false;
  // SSD1306 128x32 시작 순서. 0.96인치(128x64)를 쓰면 A8 3F, DA 12로 바꾸고 SCREEN_H를 64로 한다.
  static const uint8_t init[]={0xAE,0xD5,0x80,0xA8,0x1F,0xD3,0x00,0x40,0x8D,0x14,0x20,0x00,0xA1,0xC8,
                               0xDA,0x02,0x81,0x40,0xD9,0xF1,0xDB,0x40,0xA4,0xA6,0xAF};   // 81 40: 밝기를 낮춤
  if(!screen_cmd(init,sizeof(init))){ printf("# screen: init failed\n"); return false; }
  screen_state.node=node;
  if(xTaskCreatePinnedToCore(screen_task,"screen",3072,nullptr,2,nullptr,0)!=pdPASS) return false;
  printf("# screen: on\n");
  return true;
}

// 메인 루프에서 부른다. 값을 넘기기만 하고 그리기는 화면 작업이 한다.
static void screen_update(const ScreenState& s,int64_t ms){
  if(!screen_dev) return;
  portENTER_CRITICAL(&screen_lock);
  int node=screen_state.node;
  screen_state=s; screen_state.node=node;
  if(ms<screen_note_until) memcpy(screen_state.note,screen_note,sizeof(screen_note)); else screen_state.note[0]=0;
  portEXIT_CRITICAL(&screen_lock);
}

// 방금 한 일을 2초 동안 아래 줄에 띄운다.
static void screen_say(const char* text,int64_t ms){
  if(!screen_dev) return;
  strncpy(screen_note,text,sizeof(screen_note)-1); screen_note[sizeof(screen_note)-1]=0;
  screen_note_until=ms+2000;
}
