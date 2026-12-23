"""Bounded current-step model for the external rail. Does not load arbitrary SPICE files."""
import ctypes as c, os, sys, json, csv, math, argparse
from pathlib import Path
from design import cli,root
arg=argparse.ArgumentParser()
arg.add_argument('--rail',type=float,default=5)
arg.add_argument('--fan',type=float,default=.60)
arg.add_argument('--audio',type=float,default=.45)
arg.add_argument('--resistance',type=float,default=.18)
arg.add_argument('--rev',choices=['3','4'],default='3')
arg.add_argument('--save',action='store_true')
opts=arg.parse_args()
if not (4.75<=opts.rail<=5.25 and .3<=opts.fan<=1.5 and .05<=opts.audio<=1.2 and .03<=opts.resistance<=.8):raise ValueError("Parameters outside model range")
dll=cli.with_name('ngspice.dll')
search=os.add_dll_directory(str(dll.parent))
lib=c.CDLL(str(dll))
log=[]
@c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
def msg(line,ident,user):
    log.append(line.decode('utf8','replace'))
    return 0
@c.CFUNCTYPE(c.c_int,c.c_int,c.c_bool,c.c_bool,c.c_int,c.c_void_p)
def exited(*args):
    log.append('ngspice requested exit');return 0
lib.ngSpice_Init.argtypes=[c.c_void_p]*7
if lib.ngSpice_Init(msg,None,exited,None,None,None,None)!=0:raise RuntimeError('ngspice initialization failed')
lib.ngSpice_Command.argtypes=[c.c_char_p]
lib.ngSpice_Circ.argtypes=[c.POINTER(c.c_char_p)]
class Vector(c.Structure):
    _fields_=[('name',c.c_char_p),('kind',c.c_int),('flags',c.c_short),('real',c.POINTER(c.c_double)),('imag',c.c_void_p),('len',c.c_int)]
lib.ngGet_Vec_Info.argtypes=[c.c_char_p]
lib.ngGet_Vec_Info.restype=c.POINTER(Vector)
def vector(key):
    v=lib.ngGet_Vec_Info(key.encode())
    if not v or not v.contents.real or not 500<v.contents.len<50000:raise RuntimeError(str(log[-15:]))
    return v.contents.real[:v.contents.len]
def command(line):
    if lib.ngSpice_Command(line.encode()):raise RuntimeError(str(log[-10:]))
command('set nomoremode')
command('version')
dest=root/'hardware'/'simulation'
if opts.save:dest.mkdir(exist_ok=True)
summary=[]
for name,r,cap,fan,audio in [
    ('fan_only',opts.resistance,470,opts.fan,.05),
    ('combined',opts.resistance,470,opts.fan,opts.audio),
    ('high_R',.50,470,opts.fan,opts.audio),
    ('small_C',opts.resistance,47,opts.fan,opts.audio)]:
    if opts.rev=='4':
        deck=f"""NAMOARE rev04 J1 rail / {name} / assumed loads, not device models
.model SS14 D(IS=1e-5 N=1.05 RS=0.08)
V1 src 0 {opts.rail}
Rlead src vin {r}
Rfuse vin vfuse 0.18
Rq2 vfuse rail 0.055
Resr rail bulk 0.080
C1 bulk 0 {cap}u
C2 rail 0 100n
C3 rail 0 100n
D2 rail xiao5v SS14
Resr4 xiao5v xbulk 0.050
C4 xbulk 0 22u
C5 xiao5v 0 100n
Ixiao xiao5v 0 PWL(0 .08 1.9m .08 1.92m .35 3.5m .35 3.52m .08)
Iamp rail 0 PWL(0 .05 1.8m .05 1.82m {audio} 7m {audio} 7.02m .05)
Ifan rail 0 PWL(0 0 2m 0 2.02m {fan} 4m {fan} 4.02m .30 9m .30 9.02m 0)
RswitchL rail sdl 150k
RmoduleL rail sdl 1meg
RinL sdl 0 100k
RswitchR rail sd 470k
RmoduleR rail sd 1meg
RinR sd 0 100k
.tran 2u 10m 0 2u
.end"""
    else:
        deck=f"""NAMOARE J1 rail / {name} / assumed loads, not device models
V1 src 0 {opts.rail}
Rlead src rail {r}
Resr rail bulk 0.080
C1 bulk 0 {cap}u
C2 rail 0 100n
C3 rail 0 100n
Iamp rail 0 PWL(0 .05 1.8m .05 1.82m {audio} 7m {audio} 7.02m .05)
Ifan rail 0 PWL(0 0 2m 0 2.02m {fan} 4m {fan} 4.02m .30 9m .30 9.02m 0)
Rswitch rail sd 470k
Rmodule rail sd 1meg
Rin sd 0 100k
.tran 2u 10m 0 2u
.end"""
    lines=deck.encode().splitlines()
    if lib.ngSpice_Circ((c.c_char_p*(len(lines)+1))(*lines,None)):raise RuntimeError(str(log[-8:]))
    command('run')
    t,v,sd=map(vector,['time','v(rail)','v(sd)'])
    if len(t)!=len(v) or abs(t[-1]-.01)>1e-8 or not all(map(math.isfinite,v+sd)):raise RuntimeError('incomplete transient')
    ix=lambda sec: min(range(len(t)),key=lambda i:abs(t[i]-sec))
    row=dict(case=name,ohm=r,uF=cap,peakFan_A=fan,peakAudio_A=audio,min_V=round(min(v),5),
             after100us_V=round(v[ix(.0021)],5),sdMin_V=round(min(sd),5),sdMax_V=round(max(sd),5),
             rightWindow=(min(sd)>.77 and max(sd)<1.4))
    if opts.rev=='4':
        xv,sdl=map(vector,['v(xiao5v)','v(sdl)'])
        row.update(xiaoMin_V=round(min(xv),5),sdLMin_V=round(min(sdl),5),leftWindow=(min(sdl)>1.4))
    summary.append(row)
    if opts.save and opts.rev=='3':
        (dest/(name+'.cir')).write_text(deck+'\n',encoding='ascii')
        with (dest/(name+'.csv')).open('w',newline='') as out:
            wr=csv.writer(out);wr.writerow(['time_s','J1_V','right_SD_V']);wr.writerows(zip(t,v,sd))
    command('destroy all')
result=dict(engine=next((v for v in log if 'ngspice-' in v.lower()),'ngspice.dll'),rev='0'+opts.rev,source_V=opts.rail,results=summary)
if opts.save and opts.rev=='3':(dest/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result))
