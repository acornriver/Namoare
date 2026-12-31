// docs/live.html의 리허설 시뮬레이션(동선·전파·결정안 규칙)을 그대로 떼어 sim.js로 만든다.
// 사용: node make-sim.cjs [저장소 경로]
const fs=require('fs'),path=require('path'),{execSync}=require('child_process')
const repo=process.argv[2]||path.join(__dirname,'../..')
const html=fs.readFileSync(path.join(repo,'docs/live.html'),'utf8')
const js=html.split('<script>')[1].split('</script>')[0]
const a=js.indexOf("const $="),b=js.indexOf('function model()')
if(a<0||b<0)throw new Error('live.html 구조가 바뀌었어')
let body=js.slice(a,b).replace(/\n \$\('note'\)\.textContent=.*\n/,'\n')
if(body.includes("$('"))throw new Error('화면 코드가 섞였어: '+body.match(/\$\('[^']+'\)/)[0])
let rev='?';try{rev=execSync(`git -c safe.directory='*' -C ${repo} log -1 --format=%h -- docs/live.html`).toString().trim()}catch{}
const out=`// 자동 생성: make-sim.cjs가 docs/live.html (${rev})에서 떼어 냄. 직접 고치지 말고 live.html을 고친 뒤 다시 만든다.
(function(g){'use strict'
${body}
const api={layout,simulate,radio,place,decide,rule,cuts,link,
 get bs(){return bs},get path(){return path},get walls(){return walls},get cfg(){return cfg},get gap(){return gap},set gap(v){gap=v},get spread(){return spread},set spread(v){spread=v},
 reset(){link.fill(null);cuts.clear()}}
if(typeof module!=='undefined')module.exports=api;else g.NamoareSim=api
})(typeof window!=='undefined'?window:globalThis)
`
fs.writeFileSync(path.join(__dirname,'../../docs/station/sim.js'),out)
console.log('sim.js',out.length,'bytes, from',rev)
