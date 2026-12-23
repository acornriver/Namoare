"""NAMOARE carrier 0.4. Schematic, placement, two-layer grid routing, checks, exports.
Run with KiCad 10's python.exe. Writes hardware/rev04 only. --force replaces an existing design."""
from pathlib import Path
import csv, heapq, json, math, os, random, re, shutil, subprocess, sys, tempfile, uuid
import xml.etree.ElementTree as ET
import pcbnew
from design import cli, share, root

NAME='namoare04'; W,H=70,46; OX,OY=100,75
dest=root/'hardware'/'rev04'
def uid(key): return str(uuid.uuid5(uuid.NAMESPACE_URL,'namoare/rev04/'+key))
SHEET=uid('sheet')
G,P='GND','V5'
C7='Connector_Generic:Conn_01x07'; C3='Connector_Generic:Conn_01x03'; C2='Connector_Generic:Conn_01x02'
SOCK='Connector_PinSocket_2.54mm:PinSocket_1x07_P2.54mm_Vertical'
R8='Resistor_SMD:R_0805_2012Metric'; C8='Capacitor_SMD:C_0805_2012Metric'
HDR='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'
XH='Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical'
PH2='Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical'
PH3='Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical'
TP='TestPoint:TestPoint_Pad_D1.5mm'
# ref: value, nets by pin (None = 미연결), 보드 mm (x, y, 각도), 회로도 mm, 심볼, 풋프린트, 참조 글자 위치
parts={}
def part(ref,val,nets,pcb,sch,sym,fp,ref_at): parts[ref]=(val,nets,pcb,sch,sym,fp,ref_at)
part('J1','5V IN',['VIN',G],(10,40.5,0),(38,50),C2,XH,(11.25,36.1))
part('F1','PTC 1.1A',['VIN','VFUSE'],(10,32.6,0),(72,50),'Device:Polyfuse','Fuse:Fuse_1812_4532Metric',(10,30.1))
part('Q2','AO3401A',['PGATE',P,'VFUSE'],(17,32.3,0),(105,50),'Transistor_FET:Q_PMOS_GSD','Package_TO_SOT_SMD:SOT-23',(20.2,32.3))
part('R9','10k',['PGATE',G],(17.6,36,0),(135,50),'Device:R',R8,(17.6,37.9))
part('C1','470u / 10V',[P,G],(11.75,25.3,0),(165,50),'Device:C_Polarized','Capacitor_THT:CP_Radial_D8.0mm_P2.50mm',(6.6,25.3))
part('D2','SS14',['XIAO_5V',P],(21.4,24.2,0),(200,50),'Device:D_Schottky','Diode_SMD:D_SMA',(21.4,26.8))
part('C4','22u / 10V',['XIAO_5V',G],(15.6,3.2,0),(230,50),'Device:C',C8,(15.6,1.4))
part('C5','100n',['XIAO_5V',G],(15.6,5.74,0),(258,50),'Device:C',C8,(15.6,7.4))
part('U1','XIAO L',[None,None,None,'BCLK','LRCLK','DIN',None],(8,3.2,0),(50,92),C7,SOCK,(11.2,20.8))
part('U4','XIAO R',['XIAO_5V',G,None,'SD_R','SD_L','FAN_EN',None],(23.24,3.2,0),(85,92),C7,SOCK,(20,20.8))
part('U2','AMP L',['LRCLK','BCLK','DIN','GAIN_L','SD_L',G,P],(28,17.5,90),(125,92),C7,SOCK,(35.6,9.6))
part('U3','AMP R',['LRCLK','BCLK','DIN','GAIN_R','SD_R',G,P],(47,17.5,90),(200,92),C7,SOCK,(54.6,9.6))
part('R3','100k',['GAIN_L',P],(35.3,21.6,0),(145,92),'Device:R',R8,(35.3,23.5))
part('R6','150k',['SD_L',P],(39.1,21.6,0),(158,92),'Device:R',R8,(39.1,23.5))
part('R4','100k',['GAIN_R',P],(54.2,21.6,0),(223,92),'Device:R',R8,(54.2,23.5))
part('R5','470k',['SD_R',P],(58,21.6,0),(240,92),'Device:R',R8,(58,23.5))
part('C2','100n',[P,G],(42.9,21.6,0),(171,92),'Device:C',C8,(42.9,23.5))
part('C3','100n',[P,G],(61.8,21.6,0),(258,92),'Device:C',C8,(61.8,23.5))
part('R1','100R',['FAN_EN','GATE'],(25,29,0),(42,142),'Device:R',R8,(21.8,29))
part('R2','100k',['GATE',G],(29.2,29,0),(62,142),'Device:R',R8,(29.2,30.9))
part('Q1','AO3400A',['GATE',G,'FAN_RET'],(25.6,32.3,0),(85,142),'Transistor_FET:Q_NMOS_GSD','Package_TO_SOT_SMD:SOT-23',(28.6,32.7))
part('D1','SS14',[P,'FAN_RET'],(25,36,0),(112,142),'Device:D_Schottky','Diode_SMD:D_SMA',(29.6,36))
part('J5','FAN',[P,'FAN_RET'],(23.5,41.4,0),(147,142),C2,PH2,(29,40))
part('J6','AMP L OUT',['AL_P','AL_N'],(35,29,90),(170,134),C2,HDR,(31.8,27))
part('R7','68R',['AL_P','SL_P'],(36.2,33.6,0),(186,134),'Device:R','Resistor_SMD:R_1206_3216Metric',(36.2,35.7))
part('J7','SPK L',['SL_P',None,'AL_N'],(34.5,41.4,0),(219,134),C3,PH3,(42.3,41.4))
part('J8','AMP R OUT',['AR_P','AR_N'],(54,29,90),(170,154),C2,HDR,(50.8,27))
part('R8','68R',['AR_P','SR_P'],(55.2,33.6,0),(186,154),'Device:R','Resistor_SMD:R_1206_3216Metric',(55.2,35.7))
part('J9','SPK R',['SR_P',None,'AR_N'],(53.5,41.4,0),(219,154),C3,PH3,(61.3,41.4))
for ref,val,net,pos,x in [('TP1','5V',P,(46.5,26.5),238),('TP2','GND',G,(46.5,32),248),('TP3','SD_L','SD_L',(41.5,26.5),258),
                          ('TP4','SD_R','SD_R',(60.5,26.5),268),('TP5','GATE','GATE',(29.2,25.5),278)]:
    part(ref,val,[net],(*pos,0),(x,136),'Connector:TestPoint',TP,(pos[0],pos[1]+1.9))
for i,(x,y,fp) in enumerate([(3.2,3.2,'2.7mm_M2.5'),(66.8,3.2,'2.7mm_M2.5'),(3.2,42.8,'2.7mm_M2.5'),(66.8,42.8,'2.7mm_M2.5'),
                             (29.27,3.53,'2.2mm_M2'),(41.97,3.53,'2.2mm_M2'),(48.27,3.53,'2.2mm_M2'),(60.97,3.53,'2.2mm_M2')],1):
    part(f'H{i}','M2.5' if i<5 else 'M2',[],(x,y,0),(121+7*i,171),'Mechanical:MountingHole','MountingHole:MountingHole_'+fp,None)

def cmd(*args):
    r=subprocess.run([str(cli),*map(str,args)],capture_output=True,timeout=120)
    if r.returncode: raise RuntimeError((r.stdout+r.stderr).decode('utf8','replace')[:1500])

def schematic():
    lib={}; src={}; out=[]
    for ref,(val,nets,pcb,(x,y),key,fp,_) in parts.items():
        x,y=[round(round(c/1.27)*1.27,3) for c in (x,y)]
        group,name=key.split(':')
        if group not in src: src[group]=(share/'symbols'/(group+'.kicad_sym')).read_text(encoding='utf8')
        if key not in lib:
            s=src[group]; a=s.index('\n\t(symbol "'+name+'"')+2
            lib[key]=s[a:s.index('\n\t)',a)+3].replace('(symbol "'+name+'"','(symbol "'+key+'"',1)
        pins=re.findall(r'\(pin \w+ \w+\s*\(at (.*?)\).*?\(number "(.*?)"',lib[key],re.S)
        assert len(pins)==len(nets),(ref,key,pins)
        bom='no' if ref[0]=='H' or ref[:2]=='TP' else 'yes'
        body=f'(symbol (lib_id "{key}")(at {x} {y} 0)(unit 1)(in_bom {bom})(on_board yes)(uuid "{uid(ref)}")'
        dx,dy={'Q':(6,-1.27),'D':(-2,-5),'F':(3,-1.27),'T':(-2,-8),'H':(-2,-5)}.get(ref[0],(4,-1.27))
        for i,(prop,value) in enumerate([('Reference',ref),('Value',val),('Footprint',fp)]):
            hide='(hide yes)' if i==2 else ''
            body+=f'(property "{prop}" "{value}"(at {x+dx} {y+dy+i*2.54} 0)(effects(font(size 1.15 1.15))(justify left){hide}))'
        for loc,pin in pins:
            px,py,angle=map(float,loc.split()); a=round(x+px,3); b=round(y-py,3); tag=ref+'-'+pin
            body+=f'(pin "{pin}"(uuid "{uid(tag)}"))'
            net=nets[int(pin)-1]
            if net is None:
                out.append(f'(no_connect(at {a} {b})(uuid "{uid(tag+"nc")}"))'); continue
            w=-5.08 if angle==0 else 5.08 if angle==180 else 0
            h=-3.81 if angle==270 else 3.81 if angle==90 else 0
            u,v=round(a+w,3),round(b+h,3)
            out.append(f'(wire(pts(xy {a} {b})(xy {u} {v}))(stroke(width 0)(type default))(uuid "{uid(tag+"wire")}"))')
            out.append(f'(label "{net}"(at {u} {v} {0 if w>0 else 180})(effects(font(size 1.05 1.05))(justify {"left" if w>0 else "right"} bottom))(uuid "{uid(tag+"label")}"))')
        out.append(body+f'(instances(project "{NAME}"(path "/{SHEET}"(reference "{ref}")(unit 1)))))')
    def text(x,y,msg,size=1.25):
        out.append(f'(text "{msg}"(exclude_from_sim no)(at {x} {y} 0)(effects(font(size {size} {size}))(justify left))(uuid "{uid(msg)}"))')
    text(17,18,'NAMOARE    /    04      CARRIER',2.7)
    text(180,18,'REV 0.4   /   PROTOTYPE   /   NOT FOR WEAR',1.4)
    text(17,32,'01    POWER    /    keyed 5 V input, resettable fuse, reverse-polarity P-FET',1.6)
    text(17,74,'02    XIAO ESP32-S3',1.6); text(112,74,'03    LEFT   /   Adafruit 3006',1.6); text(187,74,'04    RIGHT   /   Adafruit 3006',1.6)
    text(17,113,'D3 BCLK   D4 LRCLK   D5 DIN   D8 FAN_EN   D9 SD_L   D10 SD_R.   Drive SD_L and SD_R open-drain only: low = shutdown, released = play.')
    text(17,118,'SD targets at 5 V with 1M on module and 100k inside the IC: left about 2.2 V, right about 1.2 V. Measure before use.')
    text(17,125,'05    FAN   /   low-side switch',1.6); text(155,125,'06    SPEAKER   /   series pads',1.6)
    text(17,172,'R7 and R8: 68R is a starting value for level reduction, not a verified hearing-safety limit. Measure SPL.')
    text(17,178,'Speaker lines are bridge-tied. Never connect either side to GND.')
    text(17,184,'D2 stops USB from feeding V5. Do not run the headset from USB and J1 at the same time.')
    return (f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{SHEET}")(paper "A4")(title_block(title "NAMOARE / CARRIER")(rev "0.4")(date "2026-12-24"))'
            f'(lib_symbols '+'\n'.join(lib.values())+')\n'+'\n'.join(out)+'(sheet_instances(path "/"(page "1"))))')

mm=pcbnew.FromMM
def vec(x,y): return pcbnew.VECTOR2I(mm(OX+x),mm(OY+y))
WIDTH={P:1.0,'VIN':1.2,'VFUSE':.8,'FAN_RET':.8,'XIAO_5V':.8,'AL_P':.6,'AL_N':.6,'SL_P':.6,'AR_P':.6,'AR_N':.6,'SR_P':.6}
STEP=.2; NX,NY=round(W/STEP),round(H/STEP); CLR=.22; VIA=.8; DRILL=.4

class Router:
    """Obstacles are axis-aligned boxes or capsules per layer; F=0, B=1."""
    def __init__(self,pads,holes): self.pads=pads; self.holes=holes; self.tracks=[]; self.vias=[]
    def mask(self,net,half,via=False):
        grid=[bytearray((NX+1)*(NY+1)) for _ in 'FB']
        def block(layers,x0,y0,x1,y1,r,round_seg=None):
            for j in range(max(0,math.floor((y0-r)/STEP)),min(NY,math.ceil((y1+r)/STEP))+1):
                for i in range(max(0,math.floor((x0-r)/STEP)),min(NX,math.ceil((x1+r)/STEP))+1):
                    x,y=i*STEP,j*STEP
                    if round_seg: d=segdist(x,y,*round_seg)
                    else: d=math.hypot(max(x0-x,0,x-x1),max(y0-y,0,y-y1))
                    if d<r-1e-6:
                        for l in layers: grid[l][j*(NX+1)+i]=1
        for l in (0,1):
            for j in range(NY+1):
                for i in range(NX+1):
                    if min(i*STEP,j*STEP,W-i*STEP,H-j*STEP)<half+.5: grid[l][j*(NX+1)+i]=1
        for p in self.pads:
            same=p['net']==net
            if same and not via: continue
            block(p['layers'],*p['box'],half+(0.1 if same else CLR))
            if p['drill']: x,y=p['at']; block((0,1),x,y,x,y,p['drill']/2+.27+half)
        for x,y,r in self.holes: block((0,1),x,y,x,y,r+.35+half)
        for n,l,a,b,w in self.tracks:
            if n!=net: block((l,),min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]),w/2+CLR+half,(*a,*b))
        for n,(x,y) in self.vias:
            block((0,1),x,y,x,y,VIA/2+half+(CLR if n!=net else .1 if via else -9))
        return grid
    def connect(self,net):
        ends=[p for p in self.pads if p['net']==net]; width=WIDTH.get(net,.3)
        free=self.mask(net,width/2); vias=self.mask(net,VIA/2,True); vok=lambda n:not(vias[0][n] or vias[1][n])
        idx=lambda p:round(p['at'][1]/STEP)*(NX+1)+round(p['at'][0]/STEP)
        tree={(l,idx(ends[0])) for l in ends[0]['layers']}; left=ends[1:]
        while left:
            goals={(l,idx(p)):p for p in left for l in p['layers']}
            boxes=[(g[1]%(NX+1),g[1]//(NX+1)) for g in goals]
            est=lambda n:min(max(abs(n%(NX+1)-a),abs(n//(NX+1)-b)) for a,b in boxes)
            heap=[(est(n),0,l,n) for l,n in tree]; heapq.heapify(heap); cost={s:0 for s in tree}; prev={}; hit=None
            while heap:
                f,g,l,n=heapq.heappop(heap)
                if g>cost[(l,n)]: continue
                if (l,n) in goals: hit=(l,n); break
                i,j=n%(NX+1),n//(NX+1)
                for di,dj in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                    a,b=i+di,j+dj
                    if not(0<=a<=NX and 0<=b<=NY): continue
                    m=b*(NX+1)+a
                    if free[l][m]: continue
                    c=g+math.hypot(di,dj)*(1.35 if l else 1)
                    if c<cost.get((l,m),1e9): cost[(l,m)]=c; prev[(l,m)]=(l,n); heapq.heappush(heap,(c+est(m),c,l,m))
                if vok(n) and not free[1-l][n]:
                    c=g+9
                    if c<cost.get((1-l,n),1e9): cost[(1-l,n)]=c; prev[(1-l,n)]=(l,n); heapq.heappush(heap,(c+est(n),c,1-l,n))
            if not hit: return False
            pad=goals[hit]; path=[hit]
            while path[-1] in prev: path.append(prev[path[-1]])
            tree.update(path); tree.update((l,idx(pad)) for l in pad['layers']); left.remove(pad)
            xy=lambda s:(round(s[1]%(NX+1)*STEP,3),round(s[1]//(NX+1)*STEP,3))
            start=path[0]
            for k in range(1,len(path)):
                p,q=path[k-1],path[k]
                if p[0]!=q[0]: self.vias.append((net,xy(p)))
                nxt=path[k+1] if k+1<len(path) else None
                turn=nxt is None or nxt[0]!=q[0] or p[0]!=q[0] or nxt[1]-q[1]!=q[1]-p[1]
                if p[0]!=q[0]: start=q
                elif turn: self.tracks.append((net,q[0],xy(start),xy(q),width)); start=q
        for p in ends:  # 격자와 패드 중심의 작은 차이를 잇는다
            c=(round(round(p['at'][0]/STEP)*STEP,3),round(round(p['at'][1]/STEP)*STEP,3))
            if math.dist(c,p['at'])>.001:
                for l in {t[1] for t in self.tracks if t[0]==net and c in t[2:4]} & set(p['layers']): self.tracks.append((net,l,p['at'],c,width))
        return True
    def ground(self,p):
        free=self.mask(G,.25); vias=self.mask(G,VIA/2,True); best=None
        for j in range(NY+1):
            for i in range(NX+1):
                n=j*(NX+1)+i; x,y=i*STEP,j*STEP; d=math.dist((x,y),p['at'])
                if d>4 or vias[0][n] or vias[1][n] or best and d>=best[0]: continue
                k=max(2,int(d/.1)); pts=[(x+(p['at'][0]-x)*t/k,y+(p['at'][1]-y)*t/k) for t in range(k+1)]
                if any(free[0][round(b/STEP)*(NX+1)+round(a/STEP)] for a,b in pts): continue
                best=(d,(round(x,3),round(y,3)))
        if not best: return False
        self.vias.append((G,best[1])); self.tracks.append((G,0,p['at'],best[1],.5)); return True
def segdist(x,y,a,b,c,d):
    u,v=c-a,d-b; q=u*u+v*v; t=max(0,min(1,((x-a)*u+(y-b)*v)/q)) if q else 0
    return math.hypot(x-a-t*u,y-b-t*v)

def board(path,netlist):
    bd=pcbnew.CreateEmptyBoard(); bd.SetFileName(str(path)); nets={}
    for n in sorted(set(netlist.values())):
        item=pcbnew.NETINFO_ITEM(bd,n); bd.Add(item); nets[n]=item
    pads=[]; holes=[]
    for ref,(val,_,(x,y,rot),_,_,fp,ref_at) in parts.items():
        group,name=fp.split(':')
        f=pcbnew.FootprintLoad(str(share/'footprints'/(group+'.pretty')),name)
        f.SetFPID(pcbnew.LIB_ID(group,name)); f.SetReference(ref); f.SetValue(val)
        f.SetPath(pcbnew.KIID_PATH('/'+uid(ref))); f.SetSheetname('/'); f.SetSheetfile(NAME+'.kicad_sch')
        if ref[0]=='H' or ref[:2]=='TP': f.SetAttributes(f.GetAttributes()|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        bd.Add(f); f.SetPosition(vec(x,y)); f.SetOrientationDegrees(rot)
        t=f.Reference(); f.Value().SetVisible(False)
        if ref_at:
            t.SetPosition(vec(*ref_at)); t.SetTextAngleDegrees(0); t.SetTextSize(pcbnew.VECTOR2I(mm(.85),mm(.85))); t.SetTextThickness(mm(.13)); t.SetKeepUpright(True)
        else: t.SetVisible(False)
        for p in f.Pads():
            c=p.GetPosition(); at=(round(pcbnew.ToMM(c.x)-OX,4),round(pcbnew.ToMM(c.y)-OY,4)); drill=pcbnew.ToMM(p.GetDrillSize().x)
            if not p.GetNumber(): holes.append((*at,drill/2)); continue
            net=netlist[(ref,p.GetNumber())]; p.SetNet(nets[net]); bb=p.GetBoundingBox()
            box=[pcbnew.ToMM(v)-o for v,o in ((bb.GetLeft(),OX),(bb.GetTop(),OY),(bb.GetRight(),OX),(bb.GetBottom(),OY))]
            pads.append(dict(ref=ref,net=net.lstrip('/'),at=at,box=box,drill=drill,layers=(0,1) if drill else (0,)))
    todo=[n for n in WIDTH]+['PGATE','GAIN_L','GAIN_R','SD_L','SD_R','GATE','FAN_EN','BCLK','LRCLK','DIN']
    # 앰프 단자대의 납땜 다리가 닿을 수 있는 자리는 비운다
    keep=[(x0+8.89+s,4.55,1.5) for x0 in (26.73,45.73) for s in (-1.8,1.7)]
    rng=random.Random(4)
    for attempt in range(40):
        r=Router(pads,holes+keep); bad=None
        for p in pads:
            if p['net']==G and not p['drill'] and p['ref'][:2]!='TP' and not r.ground(p): raise RuntimeError('GND via '+p['ref'])
        for n in todo:
            if not r.connect(n): bad=n; break
        if not bad: break
        print('retry',attempt,bad,file=sys.stderr)
        todo.remove(bad); todo.insert(rng.randrange(0,3),bad)
    else: raise RuntimeError('routing failed: '+bad)
    for p in pads:
        if p['ref']=='TP2': r.ground(p)
    for x,y in [(26,24.2),(45.1,20),(45.5,38),(63.5,33),(50,44),(5,20),(32,24),(19,44),(65,12),(5,12),(49,32),(15.6,14),(36,6),(55,6),(15.6,22)]:  # 앞뒤 접지면 연결
        m=r.mask(G,VIA/2,True); n=round(y/STEP)*(NX+1)+round(x/STEP)
        if not(m[0][n] or m[1][n]): r.vias.append((G,(x,y)))
    split=[]  # 다른 배선의 중간에 닿는 이음새에서 배선을 나눈다. 모양은 그대로다
    for n,l,a,b,w in r.tracks:
        mid={p for t in r.tracks if t[:2]==(n,l) for p in t[2:4] if segdist(*p,*a,*b)<1e-6 and min(math.dist(p,a),math.dist(p,b))>.01}
        pts=[a,*sorted(mid,key=lambda p:math.dist(p,a)),b]
        split+=[(n,l,p,q,w) for p,q in zip(pts,pts[1:])]
    r.tracks=split
    for net,l,a,b,w in r.tracks:
        t=pcbnew.PCB_TRACK(bd); t.SetStart(vec(*a)); t.SetEnd(vec(*b)); t.SetWidth(mm(w)); t.SetLayer(pcbnew.B_Cu if l else pcbnew.F_Cu); t.SetNet(nets['/'+net]); bd.Add(t)
    for net,at in r.vias:
        v=pcbnew.PCB_VIA(bd); v.SetPosition(vec(*at)); v.SetWidth(mm(VIA)); v.SetDrill(mm(DRILL)); v.SetNet(nets['/'+net]); bd.Add(v)
    def line(x0,y0,x1,y1,layer,w):
        s=pcbnew.PCB_SHAPE(bd); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(vec(x0,y0)); s.SetEnd(vec(x1,y1)); s.SetLayer(layer); s.SetWidth(mm(w)); bd.Add(s)
    def rect(x0,y0,x1,y1,layer,w):
        for a in ((x0,y0,x1,y0),(x1,y0,x1,y1),(x1,y1,x0,y1),(x0,y1,x0,y0)): line(*a,layer,w)
    rect(0,0,W,H,pcbnew.Edge_Cuts,.05)
    for x0,y0,x1,y1 in [(6.72,.4,24.52,21.3),(26.73,.99,44.51,20.04),(45.73,.99,63.51,20.04)]: rect(x0,y0,x1,y1,pcbnew.Dwgs_User,.12)
    def text(x,y,s,size=.85):
        t=pcbnew.PCB_TEXT(bd); t.SetText(s); t.SetPosition(vec(x,y)); t.SetLayer(pcbnew.F_SilkS); t.SetTextSize(pcbnew.VECTOR2I(mm(size),mm(size))); t.SetTextThickness(mm(max(.13,size*.14))); bd.Add(t)
    text(15.6,9.3,'XIAO'); text(15.6,11,'USB UP',.8); text(35.6,11.8,'AMP L'); text(54.6,11.8,'AMP R')
    for x0 in (28,47):
        for i,s in enumerate(['LRC','BCK','DIN','GA','SD','GND','VIN']): text(x0+2.54*i,14.9,s,.8)
    for i,s in enumerate(['D0','D1','D2','D3','D4','D5','D6']): text(11.1,3.2+2.54*i,s,.8)
    for i,s in enumerate(['5V','GND','3V3','D10','D9','D8','D7']): text(20.1,3.2+2.54*i,s,.8)
    text(11.25,45.1,'5V IN  +  -',.8); text(24.5,45.1,'FAN + -',.8); text(36.5,45.1,'SPK L + / -',.8); text(55.5,45.1,'SPK R + / -',.8)
    text(36.3,26.6,'OUT L + -',.8); text(55.3,26.6,'OUT R + -',.8)
    text(46.4,37.6,'NAMOARE',.9); text(46.4,39.2,'0.4 TEST',.8)
    for ref,at in (('TP1',(46.5,24.7)),('TP2',(46.5,30.2)),('TP3',(41.5,24.9)),('TP4',(60.5,24.9)),('TP5',(29.2,23.7))): text(*at,parts[ref][0],.8)
    for layer in (pcbnew.F_Cu,pcbnew.B_Cu):
        z=pcbnew.ZONE(bd); z.SetLayer(layer); z.SetNet(nets['/GND']); o=z.Outline(); o.NewOutline()
        for x,y in ((.6,.6),(W-.6,.6),(W-.6,H-.6),(.6,H-.6)): o.Append(vec(x,y))
        z.SetLocalClearance(mm(.3)); z.SetMinThickness(mm(.25)); z.SetThermalReliefGap(mm(.3)); z.SetThermalReliefSpokeWidth(mm(.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); bd.Add(z)
    pcbnew.ZONE_FILLER(bd).Fill(bd.Zones()); pcbnew.SaveBoard(str(path),bd)
    return dict(tracks=len(r.tracks),vias=len(r.vias))

def build():
    if dest.exists() and any(dest.glob('*.kicad_*')) and '--force' not in sys.argv: raise SystemExit('hardware/rev04 already exists. Use --force to replace it.')
    os.environ.setdefault('KICAD10_3DMODEL_DIR',str(share/'3dmodels'))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        d=Path(folder); s=d/(NAME+'.kicad_sch'); b=d/(NAME+'.kicad_pcb'); pro=d/(NAME+'.kicad_pro')
        project=json.loads((share/'template/kicad.kicad_pro').read_text(encoding='utf8')); project.setdefault('meta',{})['filename']=pro.name
        s.write_text(schematic(),encoding='utf8')
        xml=d/'connections.xml'; cmd('sch','export','netlist','--format','kicadxml','-o',xml,s)
        actual={(p.get('ref'),p.get('pin')):n.get('name') for n in ET.parse(xml).findall('nets/net') for p in n.findall('node')}
        for ref,item in parts.items():
            for i,net in enumerate(item[1],1):
                got=actual[(ref,str(i))]
                assert got=='/'+net if net else got.startswith('unconnected-'),(ref,i,net,got)
        stats=board(b,actual); pro.write_text(json.dumps(project,indent=2),encoding='utf8')
        cmd('sch','erc','--format','json','-o',d/'erc.json',s)
        cmd('pcb','drc','--schematic-parity','--refill-zones','--save-board','--format','json','-o',d/'drc.json',b)
        dr=json.loads((d/'drc.json').read_text(encoding='utf8')); er=json.loads((d/'erc.json').read_text(encoding='utf8'))
        checks={k:len(dr.get(k,[])) for k in ('violations','unconnected_items','schematic_parity')}; checks['erc']=sum(len(x['violations']) for x in er['sheets'])
        cmd('sch','export','pdf','-o',d/'sheet.pdf',s)
        for name,args in {'board':['--rotate','0,0,0'],'back':['--side','bottom'],'angle':['--rotate','-32,0,15']}.items():
            cmd('pcb','render','-w',1700,'-h',1150,*args,'--zoom',1.1,'--background','opaque','-o',d/(name+'.png'),b)
        with (d/'parts.csv').open('w',newline='',encoding='utf-8-sig') as io:
            w=csv.writer(io); w.writerow(['Ref','Value','Footprint','Pin nets in order','X mm','Y mm','Angle'])
            for ref,(val,nets,(x,y,a),_,_,fp,_) in parts.items(): w.writerow([ref,val,fp,' | '.join(n or 'NC' for n in nets),x,y,a])
        xml.write_text(xml.read_text(encoding='utf8').replace(str(d)+'\\','').replace(d.as_posix()+'/',''),encoding='utf8')
        dest.mkdir(exist_ok=True)
        for f in d.iterdir():
            if f.is_file() and not f.name.startswith('~') and f.suffix in ('.kicad_pro','.kicad_pcb','.kicad_sch','.pdf','.json','.csv','.xml','.png'): shutil.copyfile(f,dest/f.name)
        print(json.dumps(dict(parts=len(parts),pins=len(actual),checks=checks,**stats)))
        for k in ('violations','unconnected_items','schematic_parity'):
            for v in dr.get(k,[])[:25]: print(k,v['type'],v['severity'],[i['description'][:70]+str(i.get('pos')) for i in v['items']])
        for x in er['sheets']:
            for v in x['violations'][:15]: print('erc',v['type'],[i['description'][:80] for i in v['items']])
if __name__=='__main__': build()
