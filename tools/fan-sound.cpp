// 손선풍기 소리를 보드 없이 들어보고 규칙을 검사한다. 펌웨어와 같은 scene.hpp를 쓴다.
// 비콘에 다가갔다가 멀어지고, 신호가 끊긴 뒤 다시 잡히는 28초를 가상 신호로 만든다.
#include <cstdio>
#include <cstdlib>
#include <vector>
#include "../namsan/field/radio/src/scene.hpp"

static void need(bool ok,const char* what){ if(!ok){ std::printf("FAIL %s\n",what); std::exit(1); } }

int main(int argc,char** argv){
  Scene s; Voice v; std::vector<int16_t> pcm; int64_t cut=-1, sea=-1; int peak=0;
  double far_e=0, near_e=0, quiet_e=0, sea_e=0; int fn=0,nn=0,qn=0,sn=0;
  for(int ms=0;ms<28000;ms++){
    float dbm = ms<6000 ? -60+20*ms/6000.f : ms<9000 ? -40 : ms<12000 ? -40-30*(ms-9000)/3000.f : -45;
    bool sent = ms<12000 || ms>=22000;
    if(sent && ms%102==0) s.hear(int(std::lround(dbm))+(ms/102%3-1)*2,ms);
    if(ms%10==0) s.tick(ms);
    if(cut<0 && ms>6000 && !s.linked) cut=ms;
    if(cut>0 && sea<0 && s.wave>0) sea=ms;
    for(int i=0;i<RATE/1000;i++){
      int16_t x=v.sample(s.near,s.wave,.5f); pcm.push_back(x); peak=std::max(peak,std::abs(int(x)));
      double e=double(x)*x;
      if(ms>300&&ms<1500){far_e+=e;fn++;} if(ms>7000&&ms<9000){near_e+=e;nn++;}
      if(cut>0&&ms>cut+500&&ms<cut+1400){quiet_e+=e;qn++;} if(cut>0&&ms>cut+5500&&ms<22000){sea_e+=e;sn++;}
    }
    if(ms==23000) need(s.linked && s.wave>.4f && s.wave<.9f,"3 s return starts");
    if(ms==25500) need(s.wave==0 && s.near>.7f,"3 s return ends");
    if(ms==8000) need(breeze(s,v.swell)>.9f,"near fan");
    if(cut>0&&ms==cut+1000) need(breeze(s,v.swell)==0,"fan stops in silence");
  }
  // 버튼: 떨림은 거르고, 짧은 횟수와 1초 누름을 구분하고, 누르고 있어도 한 번만 알린다
  Button b; Stop st; int got=0,events=0; int64_t t=0;
  auto run=[&](bool down,int ms){ for(int64_t end=t+ms;t<end;t+=10){ int n=b.tick(down,t); if(n){ got=n; events++; if(n==HELD) st.stopped=!st.stopped; } st.tick(t); } };
  run(false,500); run(true,20); run(false,1000); need(events==0,"bounce ignored");
  run(true,150); run(false,800); need(events==1&&got==1&&!st.stopped,"one click");
  for(int i=0;i<3;i++){ run(true,120); run(false,200); } run(false,800); need(events==2&&got==3,"three clicks");
  run(true,980); need(events==2,"under 1 s"); run(true,5000); need(events==3&&got==HELD&&st.stopped&&st.gain==0,"hold stops once");
  run(false,60000); need(events==3&&st.gain==0,"silent for 60 s without signal rules");
  run(true,1100); run(false,1400); need(!st.stopped&&st.gain>.3f&&st.gain<.7f,"fades back"); run(false,2500); need(st.gain==1&&events==4,"full again");
  Scene z; z.level=-63; need(bars(z)==1,"1 bar"); z.level=-51.5f; need(bars(z)==3,"3 bars"); z.level=-30; need(bars(z)==5,"5 bars");
  auto rms=[](double e,int n){ return std::sqrt(e/n); };
  double f=rms(far_e,fn),n=rms(near_e,nn),q=rms(quiet_e,qn),w=rms(sea_e,sn);
  std::printf("cut %lld ms, wave +%lld ms, peak %d, rms far %.0f near %.0f silence %.0f wave %.0f\n",(long long)cut,(long long)(sea-cut),peak,f,n,q,w);
  need(cut>9000&&cut<12500,"cut time"); need(std::abs(sea-cut-SILENCE_MS)<=20,"1.5 s silence");
  need(s.linked,"signal returns"); need(peak<=int(.8*32767)+1,"peak"); need(n>f*2,"near is denser"); need(q<20,"silence"); need(w>300,"wave audible");
  if(argc>1){
    FILE* o=std::fopen(argv[1],"wb"); need(o!=nullptr,"open wav");
    uint32_t data=uint32_t(pcm.size()*2), riff=data+36, rate=RATE, bytes=RATE*2, sixteen=16; uint16_t one=1, two=2, bits=16;
    std::fwrite("RIFF",1,4,o); std::fwrite(&riff,4,1,o); std::fwrite("WAVEfmt ",1,8,o); std::fwrite(&sixteen,4,1,o); std::fwrite(&one,2,1,o); std::fwrite(&one,2,1,o);
    std::fwrite(&rate,4,1,o); std::fwrite(&bytes,4,1,o); std::fwrite(&two,2,1,o); std::fwrite(&bits,2,1,o); std::fwrite("data",1,4,o); std::fwrite(&data,4,1,o);
    std::fwrite(pcm.data(),2,pcm.size(),o); std::fclose(o);
  }
  std::puts("PASS");
}
