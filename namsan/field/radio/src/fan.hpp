#pragma once
// 작동 손선풍기 R11. XIAO ESP32-S3 + Adafruit 3006(MAX98357A) + IRLZ44N으로 켜고 끄는 5V 2선 팬.
// 핀은 PCB 0.4와 같다.
#include <atomic>
#include <cstdio>
#include <driver/gpio.h>
#include <driver/i2s_std.h>
#include <driver/ledc.h>
#include <esp_timer.h>
#include <fcntl.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <nvs.h>
#include <unistd.h>
#include "scene.hpp"

constexpr gpio_num_t BCLK=GPIO_NUM_4, LRCLK=GPIO_NUM_5, DIN=GPIO_NUM_6, FAN=GPIO_NUM_7, AMP_SD=GPIO_NUM_8;  // D3 D4 D5 D8 D9
static Scene scene;
static std::atomic<float> want_near{0}, want_wave{0}, volume{.5f}, sea_level{0};
static std::atomic<bool> beep{false};
static i2s_chan_handle_t speaker;
static bool fan_on=true;
static int64_t kick_until=0, test_until=0, told=0;

static void fan_write(float v){ ledc_set_duty(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0,uint32_t(v*1023)); ledc_update_duty(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0); }

static void audio_task(void*){
  static Voice voice; static int16_t out[256*2];
  float tone=0;
  while(true){
    float n=want_near,w=want_wave,v=volume; bool b=beep;
    for(int i=0;i<256;i++){
      int16_t x=voice.sample(b?0:n,b?0:w,v);
      if(b){ tone+=6.2831853f*660/RATE; if(tone>6.2831853f) tone-=6.2831853f; x=int16_t(std::sin(tone)*.25f*v*32767); }
      out[i*2]=out[i*2+1]=x;
    }
    sea_level=voice.swell;
    size_t done; i2s_channel_write(speaker,out,sizeof(out),&done,portMAX_DELAY);
  }
}

static void load(){
  nvs_handle_t h; if(nvs_open("fan",NVS_READONLY,&h)!=ESP_OK) return;
  int32_t v;
  if(nvs_get_i32(h,"near",&v)==ESP_OK) scene.range.near_dbm=v;
  if(nvs_get_i32(h,"cut",&v)==ESP_OK) scene.range.cut_dbm=v;
  if(nvs_get_i32(h,"vol",&v)==ESP_OK) volume=v/100.f;
  nvs_close(h);
}
static void save(){
  nvs_handle_t h; if(nvs_open("fan",NVS_READWRITE,&h)!=ESP_OK) return;
  nvs_set_i32(h,"near",scene.range.near_dbm); nvs_set_i32(h,"cut",scene.range.cut_dbm);
  nvs_set_i32(h,"vol",int32_t(volume*100+.5f)); nvs_commit(h); nvs_close(h);
}
static void show(){
  printf("# level=%.0f near=%d cut=%d volume=%.0f%% fan=%s linked=%d closeness=%.2f\n",scene.level,scene.range.near_dbm,
         scene.range.cut_dbm,volume*100.f,fan_on?"on":"off",scene.linked,scene.near);
}
static void self_test(int64_t ms){ test_until=ms+1500; kick_until=0; }

// 켜자마자 부른다. 앰프를 끄고 시작한다. SD는 LOW 또는 놓기만 하고 HIGH를 내보내지 않는다.
static void amp_mute(){
  gpio_set_level(AMP_SD,0);
  gpio_config_t sd{}; sd.pin_bit_mask=1ULL<<AMP_SD; sd.mode=GPIO_MODE_OUTPUT_OD; ESP_ERROR_CHECK(gpio_config(&sd));
  gpio_set_level(AMP_SD,0);
}

static void fan_start(){
  ledc_timer_config_t t{}; t.speed_mode=LEDC_LOW_SPEED_MODE; t.duty_resolution=LEDC_TIMER_10_BIT; t.timer_num=LEDC_TIMER_0;
  t.freq_hz=25000; t.clk_cfg=LEDC_AUTO_CLK; ESP_ERROR_CHECK(ledc_timer_config(&t));
  ledc_channel_config_t c{}; c.gpio_num=FAN; c.speed_mode=LEDC_LOW_SPEED_MODE; c.channel=LEDC_CHANNEL_0; c.timer_sel=LEDC_TIMER_0;
  ESP_ERROR_CHECK(ledc_channel_config(&c));
  load();
  i2s_chan_config_t ch=I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0,I2S_ROLE_MASTER);
  ch.auto_clear=true;
  ESP_ERROR_CHECK(i2s_new_channel(&ch,&speaker,nullptr));
  i2s_std_config_t std{};
  std.clk_cfg=I2S_STD_CLK_DEFAULT_CONFIG(RATE);
  std.slot_cfg=I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT,I2S_SLOT_MODE_STEREO);
  std.gpio_cfg.mclk=I2S_GPIO_UNUSED; std.gpio_cfg.bclk=BCLK; std.gpio_cfg.ws=LRCLK; std.gpio_cfg.dout=DIN; std.gpio_cfg.din=I2S_GPIO_UNUSED;
  ESP_ERROR_CHECK(i2s_channel_init_std_mode(speaker,&std));
  ESP_ERROR_CHECK(i2s_channel_enable(speaker));
  if(xTaskCreatePinnedToCore(audio_task,"audio",4096,nullptr,10,nullptr,1)!=pdPASS) abort();
  vTaskDelay(pdMS_TO_TICKS(100));                  // 무음을 먼저 보낸 뒤 앰프를 켠다
  gpio_set_level(AMP_SD,1);
  fcntl(STDIN_FILENO,F_SETFL,fcntl(STDIN_FILENO,F_GETFL)|O_NONBLOCK);
  int64_t now=esp_timer_get_time()/1000;
  scene.cut_at=now; self_test(now);                // 켜면 삐 소리와 바람으로 배선을 알린다
  printf("# fan ready. n near, f far, + - volume, w fan, t test, r reset, ? status\n");
}

static void command(char c,int64_t ms){
  Range& r=scene.range; int now=int(std::lround(scene.level)); bool heard=ms-scene.heard<=LOST_MS;
  if(c=='n'){ if(heard && now-r.cut_dbm>=6) r.near_dbm=now; else printf("# refused: need signal 6 dB above far\n"); }
  else if(c=='f'){ if(heard && r.near_dbm-now>=6) r.cut_dbm=now; else printf("# refused: need signal 6 dB below near\n"); }
  else if(c=='+'||c=='=') volume=std::min(1.f,volume+.1f);
  else if(c=='-') volume=std::max(0.f,volume-.1f);
  else if(c=='w') fan_on=!fan_on;
  else if(c=='t') self_test(ms);
  else if(c=='r'){ r=Range{}; volume=.5f; fan_on=true; }
  else if(c!='?') return;
  if(c!='?' && c!='t' && c!='w') save();
  show();
}

static void fan_tick(int64_t ms){
  char c; while(read(STDIN_FILENO,&c,1)==1) command(c,ms);
  scene.tick(ms); want_near=scene.near; want_wave=scene.wave;
  bool testing=ms<test_until; beep=testing && ms<test_until-900;
  float v=testing ? 1.f : fan_on ? breeze(scene,sea_level) : 0;
  static bool turning=false;
  if(v>0 && !turning) kick_until=ms+250;           // 멈춘 팬은 잠깐 세게 돌려 깨운다
  turning=v>0;
  fan_write(v>0 && ms<kick_until ? 1.f : v);
  if(ms-told>=5000){ told=ms; show(); }
}
