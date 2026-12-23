const http=require('node:http'),dgram=require('node:dgram'),fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process')
const fields=['active','stage','rssi','count','near','overlap','loss','fan','water']
const names=['mix/glitch','mix/active','mix/mode',...Array.from({length:9},(_,i)=>fields.map(k=>'h'+(i+11)+'/'+k)).flat()].map(x=>'/namoare/'+x)
function osc(name,x){
 const n=Buffer.byteLength(name),b=Buffer.alloc((n+4&~3)+8)
 b.write(name);b.write(',f',b.length-8);b.writeFloatBE(x,b.length-4);return b
}
function start(port=9000,launch=true){
 const udp=dgram.createSocket('udp4'),html=fs.readFileSync(path.join(__dirname,'../NAMOARE-Live.html'))
 let origin,timer
 function reset(){names.forEach(k=>udp.send(osc(k,k.endsWith('/rssi')?-120:0),port,'127.0.0.1'))}
 const server=http.createServer(async(req,res)=>{
 if('http://'+req.headers.host!==origin)return res.writeHead(403).end()
 if(req.url==='/'&&req.method==='GET')return res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','X-Frame-Options':'DENY'}).end(html)
 if(req.url!=='/frame'||req.method!=='POST'||req.headers.origin!==origin||req.headers['content-type']!=='application/json')return res.writeHead(403).end()
 try{
 let buf='';for await(let c of req){buf+=c;if(buf.length>8192)throw Error()}
 let frame=JSON.parse(buf)
 if(!Array.isArray(frame)||frame.length!==names.length||frame.some(v=>!Number.isFinite(v)||Math.abs(v)>150))throw Error()
 frame.forEach((x,i)=>udp.send(osc(names[i],x),port,'127.0.0.1'))
 clearTimeout(timer);timer=setTimeout(reset,900);res.writeHead(204).end()
 }catch{res.writeHead(400).end()}
 })
 server.listen(0,'127.0.0.1',()=>{
 origin='http://127.0.0.1:'+server.address().port
 if(launch){console.log(origin+'/  -> OSC UDP 127.0.0.1:'+port+' | Ctrl+C to stop')
 spawn('rundll32.exe',['url.dll,FileProtocolHandler',origin+'/'],{windowsHide:true}).on('error',()=>{})}
 })
 server.on('close',()=>{clearTimeout(timer);udp.close()})
 if(launch)process.on('SIGINT',()=>{reset();setTimeout(()=>process.exit(),160)})
 return server
}
if(require.main===module)start()
module.exports={start,names}
