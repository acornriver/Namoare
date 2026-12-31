// 거점 비콘이 USB로 넘길 한 줄(S,...)을 가상으로 만들고, 실제 줄도 같은 함수로 읽는다.
// 형식: firmware/ARCHITECTURE.md 4절
//   S,<node_id>,<active>,<best_rssi>,<beacon_cnt>,<near>,<overlap>,<loss>,<fan>,<water>,<station_id>,<station_rssi>
// near~water는 패킷과 같이 0~255로 보낸다. 읽을 때는 0~1로 바꾼다.
(function(g){'use strict'
const u8=x=>Math.round(255*Math.max(0,Math.min(1,x)))
// ESP-NOW를 이 세기보다 약하게 받으면 거점은 그 기기를 듣지 못한 것으로 본다 (가정값).
const HEAR=-90

// sim.simulate()의 한 프레임 → 거점이 받은 줄들
function lines(sim,rows,stationIndex){
 const b=sim.bs[stationIndex],out=[]
 for(const r of rows){
  if(!r.active)continue
  const s=Math.round(sim.radio(r.p,b).v)
  if(s<HEAR)continue
  out.push(['S',11+r.i,1,Math.round(Math.max(-120,r.rssi)),r.seen.length,u8(r.near),u8(r.overlap),u8(r.loss),u8(r.fan),u8(r.water),stationIndex+1,s].join(','))
 }
 return out
}

function parse(line){
 const f=String(line).trim().split(',')
 if(f[0]!=='S'||f.length<10)return null
 const n=f.slice(1).map(Number)
 if(n.slice(0,9).some(x=>!Number.isFinite(x)))return null
 const k=x=>x>1?x/255:x
 return {id:n[0],active:n[1]>0,rssi:n[2],count:n[3],near:k(n[4]),overlap:k(n[5]),loss:k(n[6]),fan:k(n[7]),water:k(n[8]),
  station:Number.isFinite(n[9])?n[9]:0,here:Number.isFinite(n[10])?n[10]:n[2]}
}

const api={lines,parse,HEAR}
if(typeof module!=='undefined')module.exports=api;else g.NamoareStation=api
})(typeof window!=='undefined'?window:globalThis)
