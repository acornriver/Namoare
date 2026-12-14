"""NAMOARE bench breakout. Deterministic KiCad 10 source, one net map for both editors."""
from pathlib import Path
import uuid, re, os, sys, json, subprocess, tempfile, shutil, csv, xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
cli=Path(os.environ.get("KICAD_CLI",r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")).resolve()
share=cli.parents[1]/"share/kicad"
def uid(key): return str(uuid.uuid5(uuid.NAMESPACE_URL,'namoare/bench03/'+key))
sheet=uid('sheet')
def cmd(*args):
    r=subprocess.run([str(cli),*map(str,args)],capture_output=True,timeout=60)
    if r.returncode: raise RuntimeError((r.stdout+r.stderr).decode('utf8','replace')[:1500])
def pinheader(n):return f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02}_P2.54mm_Vertical'
P='V5_EXT'; G='GND'; B='BCLK'; L='LRCLK'; A='DIN'; F='FAN_EN'; D='FAN_RET'; T='GATE'
rs='Resistor_SMD:R_0805_2012Metric'
cs='Capacitor_SMD:C_0805_2012Metric'
parts={}
def part(ref,val,nets,pcb,sch,lib='',fp=''):
    if ref[0]=='J':
        lib='Connector_Generic:Conn_01x%02d'%len(nets);fp=pinheader(len(nets))
    if ref[0]=='R':lib='Device:R';fp=rs
    parts[ref]=(val,nets,pcb,sch,lib,fp)
part('J1','5V IN',[P,G],(18,18.16),(45,48))
part('J2','XIAO USB',[B,L,A,G,F],(6,8),(50,96))
part('J3','AMP L',[B,L,A,G,P,P,'GAIN_L'],(32,8),(122,96))
part('J4','AMP R',[B,L,A,G,P,'SD_R','GAIN_R'],(50,8),(207,96))
part('J5','FAN 5V',[P,D],(29,32),(170,148))
part('C1','470u / 10V',[P,G],(22.5,25.5),(85,48),'Device:C_Polarized','Capacitor_THT:CP_Radial_D8.0mm_P2.50mm')
for i,x in enumerate([38,56]):
    part('C'+str(2+i),'100n',[P,G],(x,29.6),(126+36*i,48),'Device:C',cs)
part('R1','100R',[F,T],(6,29),(42,148))
part('R2','100k',[T,G],(6,34),(77,148))
part('R3','100k',['GAIN_L',P],(38,25),(152,96))
part('R4','100k',['GAIN_R',P],(56,25),(270,96))
part('R5','470k',['SD_R',P],(56,21),(237,96))
part('Q1','AO3400A',[T,G,D],(12,34),(111,148),'Transistor_FET:Q_NMOS_GSD','Package_TO_SOT_SMD:SOT-23')
part('D1','SS14',[P,D],(20,33),(226,147),'Device:D_Schottky','Diode_SMD:D_SMA')
def schematic():
    lib={};src={};instances=[]
    for ref,(val,nets,pcb,(x,y),key,fp) in parts.items():
        x,y=[round(round(c/1.27)*1.27,3) for c in (x,y)]
        group,name=key.split(':')
        if group not in src:src[group]=(share/'symbols'/(group+'.kicad_sym')).read_text(encoding='utf8')
        if key not in lib:
            source=src[group];start=source.index('\n\t(symbol "'+name+'"')+2
            lib[key]=source[start:source.index('\n\t)',start)+3].replace('(symbol "'+name+'"','(symbol "'+key+'"',1)
        pins=re.findall(r'\(pin \w+ \w+\s*\(at (.*?)\).*?\(number "(.*?)"',lib[key],re.S)
        assert len(pins)==len(nets),(key,pins)
        body=f'(symbol (lib_id "{key}")(at {x} {y} 0)(unit 1)(in_bom yes)(on_board yes)(uuid "{uid(ref)}")'
        dx=6 if ref=='Q1' else 4 if ref!='D1' else -2
        dy=-5 if ref=='D1' else -1.27
        for i,(prop,value) in enumerate([('Reference',ref),('Value',val),('Footprint',fp)]):
            hide='(hide yes)' if i==2 else ''
            body+=f'(property "{prop}" "{value}"(at {x+dx} {y+dy+i*2.54} 0)(effects(font(size 1.15 1.15))(justify left){hide}))'
        for loc,pin in pins:
            px,py,angle=map(float,loc.split());a=round(x+px,3);b=round(y-py,3)
            net=nets[int(pin)-1]; w=-5.08 if angle==0 else 5.08 if angle==180 else 0
            h=-5.08 if angle==270 else 5.08 if angle==90 else 0
            u,v=round(a+w,3),round(b+h,3)
            tag=ref+'-'+pin
            instances.append(f'(wire(pts(xy {a} {b})(xy {u} {v}))(stroke(width 0)(type default))(uuid "{uid(tag+"wire")}"))')
            j='left' if w>0 else 'right'
            instances.append(f'(label "{net}"(at {u} {v} {0 if w>0 else 180})(effects(font(size 1.05 1.05))(justify {j} bottom))(uuid "{uid(tag+"label")}"))')
            body+=f'(pin "{pin}"(uuid "{uid(tag)}"))'
        instances.append(body+f'(instances(project "namoare"(path "/{sheet}"(reference "{ref}")(unit 1)))))')
    def text(x,y,msg,size=1.25):
        instances.append(f'(text "{msg}"(exclude_from_sim no)(at {x} {y} 0)(effects(font(size {size} {size}))(justify left))(uuid "{uid(msg)}"))')
    text(17,18,'NAMOARE    /    01      BENCH INTERFACE',2.7)
    text(191,18,'REV 0.3     /     TEST ONLY     /     NOT FOR WEAR',1.4)
    text(17,29,'01    EXTERNAL 5 V    /    current-limited bench supply',1.65)
    text(195,43,'J1.1   +5 V     /     J1.2   GND')
    text(195,48,'XIAO powered by USB only. Share GND.')
    text(195,53,'Keep USB VBUS isolated from V5_EXT.')
    text(17,72,'02    XIAO ESP32-S3',1.65)
    text(90,72,'03    LEFT     /     MAX98357A',1.65)
    text(176,72,'04    RIGHT     /     MAX98357A',1.65)
    text(17,115,'D3 BCLK    D4 LRCLK    D5 DIN    D8 FAN_EN')
    text(90,115,'J3 / J4 are wire harnesses. Do not plug modules directly onto the headers.')
    text(90,120,'Pin 6 = SD, pin 7 = GAIN. Each speaker connects ONLY to its own amplifier + and - terminals.')
    text(17,129,'05    FAN    /    low-side switch, normally off',1.65)
    text(17,166,'J5.1 = +5 V     J5.2 = switched return. Two-wire blower: test ON / OFF only. Verify start current before use.')
    text(17,178,'External modules and speakers are off-board.',1.3)
    text(17,184,'SD_R assumes a 1M onboard pull-up and 100k internal pull-down.')
    text(17,190,'Check actual channel levels and acoustic output before any fitting.')
    return f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{sheet}")(paper "A4")(title_block(title "NAMOARE / BENCH CARRIER")(rev "0.3")(date "2026-12-13"))(lib_symbols '+ '\n'.join(lib.values())+')\n'+'\n'.join(instances)+'(sheet_instances(path "/"(page "1"))))'

def board():
    out=['''(kicad_pcb(version 20260206)(generator "pcbnew")(general(thickness 1.6))(paper "A4")
(layers(0 "F.Cu" signal)(2 "B.Cu" signal)(9 "F.Adhes" user)(11 "B.Adhes" user)(13 "F.Paste" user)(15 "B.Paste" user)(5 "F.SilkS" user)(7 "B.SilkS" user)(1 "F.Mask" user)(3 "B.Mask" user)(17 "Dwgs.User" user)(19 "Cmts.User" user)(21 "Eco1.User" user)(23 "Eco2.User" user)(25 "Edge.Cuts" user)(27 "Margin" user)(31 "F.CrtYd" user)(29 "B.CrtYd" user)(35 "F.Fab" user)(33 "B.Fab" user))
(setup(pad_to_mask_clearance 0))
(gr_rect(start 100 75)(end 166 117)(stroke(width 0.05)(type default))(fill no)(layer "Edge.Cuts"))''']
    for ref,(val,nets,(x,y),sch,lib,fp) in parts.items():
        group,name=fp.split(':')
        mod=(share/'footprints'/(group+'.pretty')/(name+'.kicad_mod')).read_text(encoding='utf8')
        mod=mod[mod.index('(descr '):] if '(descr ' in mod else mod.split('(layer "F.Cu")',1)[1]
        mod=re.sub(r'\(property "Reference" "[^"]*"','(property "Reference" "'+ref+'"',mod)
        mod=re.sub(r'\(property "Value" "[^"]*"','(property "Value" "'+val+'"',mod)
        mod=mod.replace('(attr ',f'(path "/{uid(ref)}")(sheetname "/")(sheetfile "namoare.kicad_sch")(attr ',1)
        mod=re.sub(r'(\(pad "(\d+)" \S+ \S+)',lambda m:m[1]+f' (net "/{nets[int(m[2])-1]}")',mod)
        out.append(f'(footprint "{fp}"(layer "F.Cu")(uuid "{uid(ref+"fp")}")(at {100+x} {75+y})'+mod)
    def pt(x,y):return f'{round(x+100,5)} {round(y+75,5)}'
    def track(net,width,*pts):
        for a,b in zip(pts,pts[1:]):
            out.append(f'(segment(start {pt(*a)})(end {pt(*b)})(width {width})(layer "F.Cu")(net "/{net}"))')
    def gnd(a,b):
        track(G,0.55,a,b)
        out.append(f'(via(at {pt(*b)})(size 0.9)(drill 0.4)(layers "F.Cu" "B.Cu")(net "/GND"))')
    for i,net in enumerate([B,L,A,G]):
        y=8+2.54*i
        track(net,.28 if i<3 else .65,(6,y),(32,y),(50,y))
    track(P,1,(18,18.16),(20,18.16),(32,18.16),(41,18.16),(50,18.16),(59,18.16))
    for x,net in [(38,'GAIN_L'),(56,'GAIN_R')]:
        track(P,.5,(x+3,18.16),(x+3,21),(x+3,25),(x+3,27),(x+.4,27),(x-.95,28.35),(x-.95,29.6))
        track(P,.3,(x+3,25),(x+.9125,25))
        track(net,.28,(x-6,23.24),(x-3,23.24),(x-1.24,25),(x-.9125,25))
        gnd((x+.95,29.6),(x+2.25,29.6))
    track(P,.32,(32,18.16),(32,20.7))
    track(P,.32,(59,21),(56.9125,21))
    track('SD_R',.28,(50,20.7),(54.7875,20.7),(55.0875,21))
    track(F,.3,(6,18.16),(6,26),(5.0875,26.9125),(5.0875,29))
    track(T,.28,(6.9125,29),(6.9125,31.5),(5.0875,33.325),(5.0875,34))
    track(T,.28,(6.9125,31.5),(9.5125,31.5),(11.0625,33.05))
    gnd((6.9125,34),(6.9125,35.65))
    gnd((11.0625,34.95),(11.0625,36.4))
    track(P,.95,(20,18.16),(20,23),(22.5,25.5),(22.5,26),(18,30.5),(18,31),(18,33))
    track(P,.85,(18,31),(28,31),(29,32))
    track(D,.55,(12.9375,34),(15.9375,37),(20,37),(22,35),(22,33))
    track(D,.8,(22,35),(28.54,35),(29,34.54))
    out.append('''(zone(net "/GND")(layer "B.Cu")(hatch edge 0.5)(connect_pads yes(clearance 0.35))(min_thickness 0.25)(fill yes(thermal_gap 0.4)(thermal_bridge_width 0.4))(polygon(pts(xy 100.6 75.6)(xy 165.4 75.6)(xy 165.4 116.4)(xy 100.6 116.4))))''')
    def label(x,y,s,sz=.85):
        out.append(f'(gr_text "{s}"(at {pt(x,y)})(layer "F.SilkS")(effects(font(size {sz} {sz})(thickness 0.15))))')
    for x,title in [(6,'XIAO'),(32,'LEFT'),(50,'RIGHT')]:label(x,3.1,title)
    for x,items in [(6,['CK','WS','DI','G','EN']),(32,['CK','WS','DI','G','5V','SD','GA']),(50,['CK','WS','DI','G','5V','SD','GA'])]:
        for i,s in enumerate(items):label(x-3.45,8+2.54*i,s,.85)
    label(18,13.4,'PWR');label(14.15,18.16,'+5');label(14.15,20.7,'GND')
    label(29,37.6,'FAN');label(31.55,32,'+');label(31.55,34.54,'-')
    label(48,35,'NAMOARE',1.85);label(48,38.5,'BENCH   /   03   +   5V',.95)
    return '\n'.join(out)+')'
def build():
    dest=root/'hardware'/'generated'
    os.environ.setdefault('KICAD10_3DMODEL_DIR',str(share/'3dmodels'))
    with tempfile.TemporaryDirectory() as config, tempfile.TemporaryDirectory(dir=root/'hardware') as folder:
        d=Path(folder); b=d/'namoare.kicad_pcb';s=d/'namoare.kicad_sch'
        project=json.loads((share/'template/kicad.kicad_pro').read_text(encoding='utf8'))
        project.setdefault('meta',{})['filename']='namoare.kicad_pro'
        (d/'namoare.kicad_pro').write_text(json.dumps(project,indent=2),encoding='utf8')
        s.write_text(schematic(),encoding='utf8');b.write_text(board(),encoding='utf8')
        cmd('sch','erc','--format','json','-o',d/'erc.json',s)
        cmd('pcb','drc','--schematic-parity','--refill-zones','--save-board','--format','json','-o',d/'drc.json',b)
        dr=json.loads((d/'drc.json').read_text(encoding='utf8'))
        er=json.loads((d/'erc.json').read_text(encoding='utf8'))
        counts={k:len(dr.get(k,[])) for k in ('violations','unconnected_items','schematic_parity')}
        counts['erc']=sum(len(sh['violations']) for sh in er['sheets'])
        cmd('sch','export','pdf','-o',d/'sheet.pdf',s)
        cmd('sch','export','netlist','--format','kicadxml','-o',d/'connections.xml',s)
        xml=d/'connections.xml'
        netlist=ET.parse(xml)
        actual={(pin.get('ref'),int(pin.get('pin'))):n.get('name') for n in netlist.findall('nets/net') for pin in n.findall('node')}
        expected={(ref,i):'/'+net for ref,item in parts.items() for i,net in enumerate(item[1],1)}
        if actual!=expected:raise ValueError('Pin mismatch: '+str(actual.items()^expected.items()))
        xml.write_text(xml.read_text(encoding='utf8').replace(str(d)+'\\','').replace(d.as_posix()+'/',''),encoding='utf8')
        with (d/'carrier.csv').open('w',newline='',encoding='utf-8-sig') as io:
            writer=csv.writer(io)
            writer.writerow(['Ref','Value','Footprint','Pin nets in order','X mm','Y mm'])
            for ref,(val,nets,(x,y),sch,lib,fp) in parts.items():writer.writerow([ref,val,fp,' | '.join(nets),x,y])
        os.environ['KICAD_CONFIG_HOME']=config
        os.environ['KICAD_CACHE_HOME']=config
        for name,angle,zoom in [('board','0,0,0',1.15),('angle','-32,0,15',1.05)]:
            cmd('pcb','render','-w',1700,'-h',1150,'--rotate',angle,'--zoom',zoom,'--background','opaque','-o',d/(name+'.png'),b)
        dest.mkdir(exist_ok=True)
        for file in d.iterdir():
            if not file.name.startswith('~') and file.suffix in ['.kicad_pro','.kicad_pcb','.kicad_sch','.pdf','.json','.csv','.xml','.png']:
                shutil.copyfile(file,dest/file.name)
        print(json.dumps(dict(folder=str(dest),parts=len(parts),pins=len(actual),checks=counts)))
if __name__=='__main__':build()

