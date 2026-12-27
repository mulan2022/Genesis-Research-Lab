'use strict'
const $=id=>document.getElementById(id)
const phases={question:'研究追问',strategy:'战略评议',proposal:'研究方案',gate:'导师立项',helper:'分身复核',execute:'研究执行',review:'独立审稿',challenge:'组会互问',response:'组会回应',meeting:'组会纪要',memory:'研究记忆',draft:'论文草稿'}
const states={stop:'停止',revise:'待修订',approve:'通过',complete:'已完成',paused:'暂停',error:'需检查',interrupted:'上次中断',incomplete:'未完成',running:'研究中'}
let data,signature='',active=new Set(),clones=0
function el(tag,cls,text){
 const e=document.createElement(tag)
 if(cls)e.className=cls
 if(text!=null)e.textContent=text
 return e
}
function entry(step){
 const r=step.report, d=el('details','entry')
 const head=el('summary','')
 head.append(el('span','key',step.key.split('-')[0]),el('b','',phases[step.phase]),el('span','author',step.name),el('time','',step.at.slice(11,16)))
 d.append(head)
 const body=el('div','explain')
 if(r.decision!=='record')body.append(el('small','outcome',states[r.decision]))
 body.append(el('p','',r.summary))
 for(const [k,label] of Object.entries({evidence:'证据',limits:'限制',sources:'来源',helpers:'分身任务',alerts:'直报'})){
  if(!r[k].length)continue
  const list=el('ul')
  for(const v of r[k])list.append(el('li','',v))
  body.append(el('h3','',label),list)
 }
 if(r.next)body.append(el('h3','','下一步'),el('p','',r.next))
 d.append(body)
 d.dataset.id=step.key
 return d
}
function records(){
 const selected=data.rounds.find(r=>String(r.number)===$('round').value)||data.rounds.at(-1)
 const view=location.hash.slice(1)||'home'
 const content=$('results')
 const opened=new Set([...content.querySelectorAll('details[open]')].map(x=>x.dataset.id))
 content.replaceChildren()
 for(const a of document.querySelectorAll('nav a'))a.classList.toggle('on',a.hash==='#'+view)
 $('overview').hidden=view!=='home'
 const options={home:'本轮交付',records:'实验记录',meetings:'课题组会',alerts:'直报中心',memory:'研究记忆'}
 $('section').textContent=options[view]||options.home
 $('roundState').textContent=states[selected?.state]||'等待首轮'
 const steps=selected?.steps||[]
 $('stats').textContent='第 '+(selected?.number||0)+' 轮　·　'+steps.length+' 份记录'
 if(view==='home'){
  const grid=el('div','pair')
  data.project.tracks.forEach((text,i)=>{
   const role=i?'phdb':'phd'
   const panel=el('article','track')
   const output=steps.find(s=>s.phase==='execute'&&s.role===role)
   panel.append(el('small','',data.members[role][0]+'　/　路径 '+(i?'B':'A')),el('h3','',text),el('p','',output?.report.summary||'尚未提交结果'))
   grid.append(panel)
  })
  content.append(grid)
 }
 const filtered=steps.filter(s=>view==='home'?['gate','review','meeting','draft'].includes(s.phase):
   view==='meetings'?['challenge','response','meeting'].includes(s.phase):view==='alerts'?s.report.alerts.length:view==='memory'?s.phase==='memory':true)
 for(const s of filtered){
  const det=entry(s)
  if(view==='meetings'||view==='alerts'||view==='memory'||opened.has(s.key))det.open=true
  content.append(det)
 }
 if(!filtered.length)content.append(el('div','nothing',view==='alerts'?'本轮没有直报。':steps.length?'本阶段尚未交付。':'等待研究进程提交第一份记录。'))
}
function render(){
 const p=data.project
 document.title=p.title+' · Genesis Research Lab'
 $('study').textContent=p.title
 $('question').textContent=p.question
 $('criteria').textContent=p.criteria
 $('mode').textContent={local:'离线计算示例',command:'命令行适配器',codex:'Codex'}[p.backend]
 $('control').textContent=data.paused?'恢复研究':'暂停研究'
 $('control').title='当前阶段结束后生效'
 $('run').textContent=data.paused?'已请求暂停':states[data.status.state]||'就绪'
 $('errorBox').hidden=!data.status.error
 $('errorBox').textContent=data.status.error||''
 const jobs=Object.entries(data.status.active||{})
 active=new Set(jobs.map(x=>x[1]))
 clones=jobs.filter(x=>x[1].startsWith('fellow-')).length
 $('people').replaceChildren()
 for(const [id,[name,role]] of Object.entries(data.members)){
  const item=el('div','person')
  const pic=Journal.avatar(id,data.members[id])
  const desc=el('a','name')
  desc.href='/chat?to='+id
  desc.title='在群聊中 @'+name
  desc.append(el('b','',name),el('small','',role))
  const label=el('span','state'+(active.has(id)?' live':''))
  label.append(el('i'),document.createTextNode(active.has(id)?'工作中':'待命'))
  desc.append(label)
  item.append(pic,desc)
  $('people').append(item)
 }
 $('labels').replaceChildren()
 for(const [id,x,y] of [['phd',130,150],['phdb',244,150],['mentor',64,82],['review',384,82],['strategy',367,151]]){
  const b=el('a','badge'+(active.has(id)?' live':''),data.members[id][0])
  b.href='/chat?to='+id
  b.style.left=x/448*100+'%';b.style.top=y/236*100+'%';$('labels').append(b)
  const sprite=Journal.trigger(id,data.members[id],'sprite-note')
  sprite.style.left=b.style.left;sprite.style.top=b.style.top
  $('labels').append(sprite)
 }
 $('working').textContent=jobs.length+' 项进行中'
 const prev=$('round').value
 $('round').replaceChildren()
 for(const r of [...data.rounds].reverse())$('round').append(new Option('第 '+r.number+' 轮',r.number))
 if(data.rounds.some(r=>String(r.number)===prev))$('round').value=prev
 records()
}
async function load(){
 try{
  const response=await fetch('/state',{cache:'no-store',signal:AbortSignal.timeout(8000)})
  if(!response.ok)throw Error()
  data=await response.json()
  const sig=JSON.stringify(data)
  if(sig!==signature){render();signature=sig}
  $('signal').className='good';$('status').textContent='本机已连接'
 }catch(e){$('status').textContent='连接中断';$('signal').className='';console.error(e)}
}
$('control').onclick=async()=>{
 if(!data)return
 $('control').disabled=true
 try{
  const response=await fetch(data.paused?'/resume':'/pause',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})
  if(!response.ok)throw Error()
  await load()
 }catch{$('status').textContent='操作失败'}finally{$('control').disabled=false}
}
$('round').onchange=records
window.onhashchange=()=>{if(data){records();scrollTo(0,0)}}
const reduce=matchMedia('(prefers-reduced-motion: reduce)')
function frame(){if(!document.hidden&&!$('overview').hidden)Art.paint($('room'),active,reduce.matches?0:performance.now(),clones)}
frame();setInterval(frame,100)
async function poll(){await load();setTimeout(poll,document.hidden?12000:3000)}
Art.start(poll)
