#pragma once
// 신호 세기를 소리와 바람으로 바꾸는 계산. 하드웨어 코드가 없어 PC에서도 돌아간다(tools/fan-sound.cpp).
#include <algorithm>
#include <cmath>
#include <cstdint>

struct Range { int near_dbm=-40, cut_dbm=-63; };   // 가까움, 끊김. 현장에서 바꾼다
constexpr int LOST_MS=900, SILENCE_MS=1500, WAVE_IN_MS=4000, RETURN_MS=3000, BACK_DB=3;
constexpr int RATE=32000;                          // MAX98357A가 받는 주파수

struct Scene {
  Range range;
  float level=-100, near=0, wave=0;                // 평균 세기, 가까움 0~1, 파도 0~1
  bool linked=false;
  float wave_from=0;                               // 돌아올 때 남아 있던 파도
  int64_t heard=-100000, cut_at=0, back_at=0;
  void hear(int rssi,int64_t ms){
    level = ms-heard>LOST_MS ? float(rssi) : level+.25f*(rssi-level);
    heard=ms;
  }
  void tick(int64_t ms){
    bool fresh=ms-heard<=LOST_MS;
    // 경계에서 켜졌다 꺼지지 않도록 돌아올 때는 3 dB 더 세야 한다
    bool on=fresh && level>=range.cut_dbm+(linked?0:BACK_DB);
    if(linked && !on) cut_at=ms;
    if(!linked && on){ back_at=ms; wave_from=wave; }
    linked=on;
    float span=float(std::max(6,range.near_dbm-range.cut_dbm));
    // 돌아오면 3초 동안 파도가 빠지고 잎이 차오른다
    float back=std::clamp(float(ms-back_at)/RETURN_MS,0.f,1.f);
    near = on ? std::clamp((level-range.cut_dbm)/span,0.f,1.f)*back : 0;
    wave = on ? wave_from*(1-back) : std::clamp(float(ms-cut_at-SILENCE_MS)/WAVE_IN_MS,0.f,1.f);
  }
};

// 버튼 하나로 길게 누르기와 짧게 누른 횟수를 구분한다
constexpr int HOLD_MS=1000, CLICK_GAP_MS=450, SETTLE_MS=30, STOP_MS=2000, START_MS=3000;
constexpr int HELD=-1;
struct Button {
  bool raw=false, down=false, held=false;
  int clicks=0;
  int64_t raw_at=0, edge=0;
  // 0은 아무 일 없음, HELD는 1초 누름, 1 이상은 짧게 누른 횟수
  int tick(bool pressed,int64_t ms){
    if(pressed!=raw){ raw=pressed; raw_at=ms; }
    if(raw!=down && ms-raw_at>=SETTLE_MS){          // 접점 떨림을 거른다
      down=raw; edge=ms;
      if(down) held=false; else if(!held) clicks++;
    }
    if(down && !held && ms-edge>=HOLD_MS){ held=true; clicks=0; return HELD; }
    if(!down && clicks && ms-edge>=CLICK_GAP_MS){ int n=clicks; clicks=0; return n; }
    return 0;
  }
};

// 신호와 관계없이 2초에 걸쳐 멈추고 3초에 걸쳐 돌아온다
struct Stop {
  bool stopped=false;
  float gain=1;                                    // 소리와 바람에 곱한다
  int64_t last=0;
  void tick(int64_t ms){
    float step=float(ms-last)/(stopped?STOP_MS:START_MS); last=ms;
    gain=std::clamp(gain+(stopped?-step:step),0.f,1.f);
  }
};

// 신호 세기를 삐 소리 1~5번으로. 끊기는 곳 근처가 1, 가까운 곳이 5
inline int bars(const Scene& s){
  float span=float(std::max(6,s.range.near_dbm-s.range.cut_dbm));
  return 1+int(std::clamp((s.level-s.range.cut_dbm)/span,0.f,1.f)*4+.5f);
}

// 잎은 부딪히는 짧은 잡음 알갱이, 파도는 느리게 부푸는 잡음이다.
struct Voice {
  uint32_t seed=0x6e616d6f;
  float grain[6]={}, decay[6]={}, low=0, low2=0, prev=0, leaf_gain=0, wave_gain=0, phase=0;
  int next=0;
  float swell=0;                                   // 파도의 현재 높이. 팬도 이 값을 따른다
  float random(){ seed^=seed<<13; seed^=seed>>17; seed^=seed<<5; return seed/4294967296.f; }
  int16_t sample(float near,float wave,float volume){
    leaf_gain+=.0004f*((near>0?1.f:0.f)-leaf_gain); wave_gain+=.0004f*(wave-wave_gain);
    float white=random()*2-1, high=white-prev; prev=white;
    if(near>0 && random()<(5+150*near*near)/RATE){
      grain[next]=.25f+.75f*random(); decay[next]=std::exp(-1.f/(RATE*(.004f+.03f*random()))); next=(next+1)%6;
    }
    float leaves=0;
    for(int i=0;i<6;i++){ leaves+=grain[i]; grain[i]*=decay[i]; }
    leaves=std::min(leaves,1.6f)*high*.42f*leaf_gain;
    phase+=1.f/(RATE*7.f); if(phase>=1) phase-=1;  // 7초에 한 번
    float s=.5f-.5f*std::cos(6.2831853f*phase); swell=(.12f+.88f*s*s)*wave_gain;
    float k=.03f+.12f*s; low+=k*(white-low); low2+=k*(low-low2);
    float sea=(low2*4.5f+white*.05f)*swell;
    if(wave<=0 && wave_gain<.001f) phase=0;
    return int16_t(std::clamp((leaves+sea)*volume,-.8f,.8f)*32767);
  }
};

// 바람 0~1. 약한 신호에서도 멈추지 않게 바닥값을 둔다.
inline float breeze(const Scene& s,float swell){
  if(s.linked) return .45f+.55f*s.near;
  return swell>.25f ? .45f+.4f*swell : 0;
}
