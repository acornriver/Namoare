// 점검 화면(OLED 128x32)이 어떻게 보일지 PBM 그림으로 만든다. 펌웨어와 같은 screen_draw.hpp를 쓴다.
// g++ -std=c++17 -O2 -I namsan/field/radio/src tools/screen-preview.cpp -o screen-preview && ./screen-preview 폴더
#include "screen_draw.hpp"
#include <string>

static void save(const ScreenDraw& d,const std::string& path,int scale=4){
  FILE* f=fopen(path.c_str(),"wb"); if(!f){ perror(path.c_str()); return; }
  fprintf(f,"P1\n%d %d\n",SCREEN_W*scale,SCREEN_H*scale);
  for(int y=0;y<SCREEN_H*scale;y++){ for(int x=0;x<SCREEN_W*scale;x++) fputs(d.at(x/scale,y/scale)?"0 ":"1 ",f); fputc('\n',f); }
  fclose(f);
}

int main(int argc,char** argv){
  std::string dir=argc>1?argv[1]:".";
  ScreenDraw d; ScreenState s;
  s.heard=true; s.linked=true; s.level=-52; d.draw(s); save(d,dir+"/screen-on.pbm");
  s.level=-66; s.linked=false; d.draw(s); save(d,dir+"/screen-cut.pbm");
  s.heard=false; d.draw(s); save(d,dir+"/screen-none.pbm");
  s.heard=true; s.linked=true; s.level=-41; snprintf(s.note,sizeof(s.note),"NEAR SAVED -41"); d.draw(s); save(d,dir+"/screen-saved.pbm");
  return 0;
}
