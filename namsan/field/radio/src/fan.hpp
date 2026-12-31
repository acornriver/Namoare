#pragma once
// 작동 손선풍기 R11. XIAO ESP32-S3 + Adafruit 3006(MAX98357A) + IRLZ44N으로 켜고 끄는 5V 2선 팬.
// 핀은 PCB 0.4와 같다. 버튼은 앰프가 하나라 비는 D10을 쓴다.
// 평소에는 1초 눌러 멈추기만 된다. 누른 채로 켜면 시험 모드이고 짧게 누른 횟수로 조절한다.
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
#include "screen.hpp"

constexpr gpio_num_t BCLK=GPIO_NUM_4, LRCLK=GPIO_NUM_5, DIN=GPIO_NUM_6, FAN=GPIO_NUM_7, AMP_SD=GPIO_NUM_8, BUTTON=GPIO_NUM_9;  // D3 D4 D5 D8 D9 D10
static Scene scene;
static Stop stop;
static Button button;
static bool bench=false;                           // 시험 모드
static std::atomic<float> want_near{0}, want_wave{0}, volume{.5f}, gain{1}, sea_level{0};
static std::atomic<float> tone{0};                 // 0은 장면 소리, 음수는 무음, 양수는 삐 소리 Hz
static i2s_chan_handle_t speaker;
static bool fan_on=true;
static int fan_hz=25000;                           // 2선 팬 실측용: 25000 Hz 또는 100 Hz
static int64_t kick_until=0, test_until=0, told=0;

static void fan_freq(int hz){ fan_hz=(hz==100)?100:25000; ledc_set_freq(LEDC_LOW_SPEED_MODE,LEDC_TIMER_0,fan_hz); }
static void fan_write(float v){ ledc_set_duty(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0,uint32_t(v*1023)); ledc_update_duty(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0); }

static void audio_task(void*){
  static Voice voice; static int16_t out[256*2];
  float phase=0;
  while(true){
    float n=want_near,w=want_wave,v=volume,g=gain,hz=tone;
    for(int i=0;i<256;i++){
      int16_t x=int16_t(voice.sample(hz?0:n,hz?0:w,v)*g);
      if(hz>0){ phase+=6.2831853f*hz/RATE; if(phase>6.2831853f) phase-=6.2831853f; x=int16_t(std::sin(phase)*.25f*v*32767); }
      else if(hz<0) x=0;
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
  if(nvs_get_i32(h,"pwm",&v)==ESP_OK && (v==100 || v==25000)) fan_hz=v;
  nvs_close(h);
}
static void save(){
  nvs_handle_t h; if(nvs_open("fan",NVS_READWRITE,&h)!=ESP_OK) return;
  nvs_set_i32(h,"near",scene.range.near_dbm); nvs_set_i32(h,"cut",scene.range.cut_dbm);
  nvs_set_i32(h,"vol",int32_t(volume*100+.5f)); nvs_set_i32(h,"pwm",fan_hz); nvs_commit(h); nvs_close(h);
}
static void show(){
  printf("# level=%.0f near=%d cut=%d volume=%.0f%% fan=%s pwm=%dHz linked=%d closeness=%.2f stopped=%d\n",scene.level,scene.range.near_dbm,
         scene.range.cut_dbm,volume*100.f,fan_on?"on":"off",fan_hz,scene.linked,scene.near,stop.stopped);
}
static void self_test(int64_t ms){ test_until=ms+1500; kick_until=0; }

// 삐 소리로 답한다. 높은 소리 n번은 됨, 낮고 긴 소리 한 번은 안 됨
static int chime_left=0; static float chime_hz=0; static int64_t chime_at=0; static int chime_on=0;
static void chime(int n,int64_t ms){ chime_left=n>0?n:1; chime_hz=n>0?880.f:220.f; chime_on=n>0?110:600; chime_at=ms+150; }
static float chime_tone(int64_t ms){
  if(!chime_left) return 0;
  if(ms<chime_at) return -1;
  if(ms<chime_at+chime_on) return chime_hz;
  if(ms>=chime_at+chime_on+140){ chime_at=ms; if(!--chime_left) return 0; return chime_hz; }
  return -1;
}

// 켜자마자 부른다. 앰프를 끄고 시작한다. SD는 LOW 또는 놓기만 하고 HIGH를 내보내지 않는다.
static void amp_mute(){
  gpio_set_level(AMP_SD,0);
  gpio_config_t sd{}; sd.pin_bit_mask=1ULL<<AMP_SD; sd.mode=GPIO_MODE_OUTPUT_OD; ESP_ERROR_CHECK(gpio_config(&sd));
  gpio_set_level(AMP_SD,0);
}

static void fan_start(){
  gpio_config_t b{}; b.pin_bit_mask=1ULL<<BUTTON; b.mode=GPIO_MODE_INPUT; b.pull_up_en=GPIO_PULLUP_ENABLE; ESP_ERROR_CHECK(gpio_config(&b));  // 누르면 GND
  load();
  ledc_timer_config_t t{}; t.speed_mode=LEDC_LOW_SPEED_MODE; t.duty_resolution=LEDC_TIMER_10_BIT; t.timer_num=LEDC_TIMER_0;
  t.freq_hz=fan_hz; t.clk_cfg=LEDC_AUTO_CLK; ESP_ERROR_CHECK(ledc_timer_config(&t));
  ledc_channel_config_t c{}; c.gpio_num=FAN; c.speed_mode=LEDC_LOW_SPEED_MODE; c.channel=LEDC_CHANNEL_0; c.timer_sel=LEDC_TIMER_0;
  ESP_ERROR_CHECK(ledc_channel_config(&c));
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
  stop.last=now;
  if(gpio_get_level(BUTTON)==0){ bench=true; button.raw=button.down=button.held=true; }   // 이번 누름은 세지 않는다
  if(bench) screen_start(NODE_ID);                 // 점검 화면은 시험 모드에서만 켠다
  scene.cut_at=now; self_test(now); if(bench){ chime(3,now+1500); printf("# bench mode\n"); }  // 켜면 삐 소리와 바람으로 배선을 알린다
  printf("# fan ready. n near, f far, + - volume, w fan, p pwm(25k/100Hz), t test, s stop/start, r reset, ? status\n");
}

static bool command(char c,int64_t ms){
  bool ok=true;
  Range& r=scene.range; int now=int(std::lround(scene.level)); bool heard=ms-scene.heard<=LOST_MS;
  if(c=='n'){ if(heard && now-r.cut_dbm>=6) r.near_dbm=now; else ok=false,printf("# refused: need signal 6 dB above far\n"); }
  else if(c=='f'){ if(heard && r.near_dbm-now>=6) r.cut_dbm=now; else ok=false,printf("# refused: need signal 6 dB below near\n"); }
  else if(c=='+'||c=='=') volume=std::min(1.f,volume+.1f);
  else if(c=='-') volume=std::max(0.f,volume-.1f);
  else if(c=='w') fan_on=!fan_on;
  else if(c=='p') fan_freq(fan_hz==25000?100:25000);
  else if(c=='t') self_test(ms);
  else if(c=='s') stop.stopped=!stop.stopped;
  else if(c=='r'){ r=Range{}; volume=.5f; fan_on=true; fan_freq(25000); }
  else if(c!='?') return false;
  if(c!='?' && c!='t' && c!='w' && c!='s') save();
  show(); return ok;
}

static void press(int n,int64_t ms){
  static int mark=0;
  char say[17];
  if(n==HELD){ command('s',ms); screen_say(stop.stopped?"STOPPING":"RESUMING",ms); return; }
  if(!bench) return;                               // 전시 중 짧은 누름은 무시한다
  bool heard=ms-scene.heard<=LOST_MS;
  if(n==1){                                        // 기록에 표시를 남기고 세기를 들려준다
    printf("# mark %d level=%.0f heard=%d\n",++mark,scene.level,heard); chime(heard?bars(scene):0,ms);
    snprintf(say,sizeof(say),"MARK %d",mark); screen_say(say,ms);
  }
  else if(n==2){ bool ok=command('n',ms); chime(ok?2:0,ms);     // 여기를 가까운 곳으로
    if(ok) snprintf(say,sizeof(say),"NEAR SAVED %d",scene.range.near_dbm); else snprintf(say,sizeof(say),"NEAR REFUSED");
    screen_say(say,ms); }
  else if(n==3){ bool ok=command('f',ms); chime(ok?3:0,ms);     // 여기를 끊기는 곳으로
    if(ok) snprintf(say,sizeof(say),"FAR SAVED %d",scene.range.cut_dbm); else snprintf(say,sizeof(say),"FAR REFUSED");
    screen_say(say,ms); }
  else if(n==4){ command('w',ms); chime(fan_on?4:1,ms); screen_say(fan_on?"FAN ON":"FAN OFF",ms); }
  else if(n==5){ command('p',ms); chime(fan_hz==100?5:1,ms); screen_say(fan_hz==100?"PWM 100HZ":"PWM 25K",ms); }  // PWM 100 Hz(5번) ↔ 25 kHz(1번)
  else { chime(0,ms); screen_say("PRESS 1-5",ms); }
}

static void fan_tick(int64_t ms){
  char c; while(read(STDIN_FILENO,&c,1)==1) command(c,ms);
  scene.tick(ms); want_near=scene.near; want_wave=scene.wave;
  if(int n=button.tick(gpio_get_level(BUTTON)==0,ms)) press(n,ms);
  stop.tick(ms); gain=stop.gain;
  bool testing=ms<test_until;
  tone = testing ? (ms<test_until-900?660.f:-1.f) : chime_tone(ms);
  gpio_set_level(AMP_SD,testing || chime_left || stop.gain>0);   // 다 멈추면 앰프도 끈다
  float v=testing ? 1.f : fan_on ? breeze(scene,sea_level)*stop.gain : 0;
  static bool turning=false;
  if(v>0 && !turning) kick_until=ms+250;           // 멈춘 팬은 잠깐 세게 돌려 깨운다
  turning=v>0;
  fan_write(v>0 && ms<kick_until ? 1.f : v);
  if(bench){
    ScreenState st; st.heard=ms-scene.heard<=LOST_MS; st.linked=scene.linked; st.stopped=stop.stopped; st.level=scene.level;
    st.near_dbm=scene.range.near_dbm; st.cut_dbm=scene.range.cut_dbm; st.volume=int(volume*100+.5f); st.fan_on=fan_on; st.pwm_hz=fan_hz;
    screen_update(st,ms);
  }
  if(ms-told>=5000){ told=ms; show(); }
}
