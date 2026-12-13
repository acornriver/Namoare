// NM-01, mm. Placeholder dimensions. Verify with a paper template first.
width=76; height=94; thickness=2;
pitchX=44; pitchY=60; hole=3.3;
vents=false;
$fn=120;
module plate(){
 difference(){
  scale([width/2,height/2]) circle(1);
  for(x=[-1,1],y=[-1,1]) translate([x*pitchX/2,y*pitchY/2]) circle(d=hole);
  if(vents) for(x=[-12:4:12]) translate([x,-29]) hull(){
    circle(d=1.6); translate([0,6]) circle(d=1.6);
  }
 }
}
if($preview) linear_extrude(thickness) plate(); else plate(); // F6 for DXF
