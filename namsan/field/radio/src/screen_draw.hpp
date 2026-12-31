#pragma once
// 점검용 OLED(SSD1306 128x32)에 그릴 그림. 하드웨어 코드가 없어 PC에서도 돌아간다(tools/screen-preview.cpp).
// 화면 메모리는 SSD1306과 같은 순서다. 8줄 묶음(page) 4개, 한 묶음에 가로 128칸, 1바이트의 아래 비트가 위쪽 점이다.
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>

constexpr int SCREEN_W=128, SCREEN_H=32;

struct ScreenState {
  int node=11;                  // 장치 번호
  bool heard=false;             // 0.9초 안에 신호를 받았는지
  bool linked=false;            // 끊김 기준보다 센지 (소리가 이어진 상태)
  bool stopped=false;           // 버튼으로 멈춤
  float level=-100;             // 평균 세기 dBm
  int near_dbm=-40, cut_dbm=-63;
  int volume=50;                // %
  bool fan_on=true;
  int pwm_hz=25000;
  char note[17]="";             // 방금 한 일. 비어 있으면 아래 줄에 설정을 보여 준다
};

struct ScreenDraw {
  uint8_t px[SCREEN_W*SCREEN_H/8];
  void clear(){ memset(px,0,sizeof(px)); }
  void dot(int x,int y){ if(x>=0 && x<SCREEN_W && y>=0 && y<SCREEN_H) px[(y/8)*SCREEN_W+x]|=uint8_t(1<<(y%8)); }
  bool at(int x,int y) const { return px[(y/8)*SCREEN_W+x]>>(y%8)&1; }
  void box(int x0,int y0,int x1,int y1,bool fill){
    for(int y=y0;y<=y1;y++) for(int x=x0;x<=x1;x++) if(fill || y==y0 || y==y1 || x==x0 || x==x1) dot(x,y);
  }

  // 5x7 글꼴. 대문자, 숫자, 몇 가지 기호만 있다. 없는 글자는 빈칸이다.
  static const uint8_t* glyph(char c){
    static const char keys[]=" -.%:0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    static const uint8_t font[][5]={
      {0,0,0,0,0},{8,8,8,8,8},{0,0x60,0x60,0,0},{0x23,0x13,8,0x64,0x62},{0,0x36,0x36,0,0},
      {0x3E,0x51,0x49,0x45,0x3E},{0,0x42,0x7F,0x40,0},{0x42,0x61,0x51,0x49,0x46},{0x21,0x41,0x45,0x4B,0x31},
      {0x18,0x14,0x12,0x7F,0x10},{0x27,0x45,0x45,0x45,0x39},{0x3C,0x4A,0x49,0x49,0x30},{1,0x71,9,5,3},
      {0x36,0x49,0x49,0x49,0x36},{6,0x49,0x49,0x29,0x1E},
      {0x7E,0x11,0x11,0x11,0x7E},{0x7F,0x49,0x49,0x49,0x36},{0x3E,0x41,0x41,0x41,0x22},{0x7F,0x41,0x41,0x22,0x1C},
      {0x7F,0x49,0x49,0x49,0x41},{0x7F,9,9,9,1},{0x3E,0x41,0x49,0x49,0x7A},{0x7F,8,8,8,0x7F},
      {0,0x41,0x7F,0x41,0},{0x20,0x40,0x41,0x3F,1},{0x7F,8,0x14,0x22,0x41},{0x7F,0x40,0x40,0x40,0x40},
      {0x7F,2,0x0C,2,0x7F},{0x7F,4,8,0x10,0x7F},{0x3E,0x41,0x41,0x41,0x3E},{0x7F,9,9,9,6},
      {0x3E,0x41,0x51,0x21,0x5E},{0x7F,9,0x19,0x29,0x46},{0x46,0x49,0x49,0x49,0x31},{1,1,0x7F,1,1},
      {0x3F,0x40,0x40,0x40,0x3F},{0x1F,0x20,0x40,0x20,0x1F},{0x3F,0x40,0x38,0x40,0x3F},{0x63,0x14,8,0x14,0x63},
      {7,8,0x70,8,7},{0x61,0x51,0x49,0x45,0x43}};
    const char* k=strchr(keys,c);
    return font[(k && c) ? k-keys : 0];
  }
  // scale배 크기로 쓰고 끝난 x를 돌려준다. 글자 사이는 scale칸.
  int text(int x,int y,const char* s,int scale=1){
    for(;*s;s++){
      const uint8_t* g=glyph(*s);
      for(int cx=0;cx<5;cx++) for(int cy=0;cy<7;cy++) if(g[cx]>>cy&1)
        for(int dx=0;dx<scale;dx++) for(int dy=0;dy<scale;dy++) dot(x+cx*scale+dx,y+cy*scale+dy);
      x+=6*scale;
    }
    return x;
  }
  static int width(const char* s,int scale=1){ return int(strlen(s))*6*scale-scale; }

  // 위: 큰 세기 숫자와 상태. 가운데: 끊김(왼쪽 끝)에서 가까움(오른쪽 끝)까지 막대. 아래: 설정 또는 방금 한 일.
  void draw(const ScreenState& s){
    clear();
    char big[8];
    if(s.heard) snprintf(big,sizeof(big),"%d",int(std::lround(s.level))); else snprintf(big,sizeof(big),"--");
    int x=text(0,0,big,2);
    text(x+2,7,"DBM");
    char id[6]; snprintf(id,sizeof(id),"R%d",s.node);
    text(SCREEN_W-width(id),0,id);
    const char* state = s.stopped ? "STOP" : !s.heard ? "NONE" : s.linked ? "ON" : "CUT";
    text(SCREEN_W-width(state),8,state);
    // 막대. 기준값 사이에서 얼마나 가까운지
    box(0,17,SCREEN_W-1,21,false);
    if(s.heard){
      float span=float(s.near_dbm-s.cut_dbm>6 ? s.near_dbm-s.cut_dbm : 6);
      float t=(s.level-s.cut_dbm)/span; t=t<0?0:t>1?1:t;
      int w=int(std::lround(t*(SCREEN_W-3)));
      if(w>0) box(1,18,w,20,true);
    }
    if(s.note[0]) text(0,25,s.note);
    else {
      char line[24];
      snprintf(line,sizeof(line),"N%d F%d V%d %s",s.near_dbm,s.cut_dbm,s.volume,s.fan_on?(s.pwm_hz==100?"100HZ":"25K"):"FAN-");
      text(0,25,line);
    }
  }
};
