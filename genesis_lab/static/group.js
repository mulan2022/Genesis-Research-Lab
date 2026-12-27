'use strict'
const $=id=>document.getElementById(id)
const colors={phd:'#6ee4c0',phdb:'#ff9eb0',mentor:'#a5b4ff',review:'#c4a1ff',strategy:'#ffb581',user:'#7fcffa',memory:'#a8d7a2',fellow:'#6dd9f0',owner:'#65e7c1'}
const notices={waiting:'等待通知',pending:'等待本人工作会话',reading:'正在阅读',answered:'已回复',seen:'已送达',failed:'临时会话回复失败，可重新 @'}
const workState={pending:'待同步主会话',synced:'已同步主会话',isolated:'独立评议隔离'}
let members={},quoted=null,sending=false,older=false,ready=false,request=0,signature='',retry=null
const messages=new Map(),delivery=new Map()
function node(tag,cls,text){
 const el=document.createElement(tag)
 if(cls)el.className=cls
 if(text!=null)el.textContent=text
 return el
}
function face(id){
 if(id==='owner')return node('div','pic me','我')
 if(Object.hasOwn(members,id))return Journal.avatar(id,members[id])
 if(!Object.hasOwn(colors,id))id='fellow'
 const pic=node('div','pic'),canvas=node('canvas')
 pic.style.backgroundColor=colors[id]+'24'
 pic.append(canvas);Art.avatar(canvas,id)
 return pic
}
function roster(){
 const people=Object.entries(members)
 $('count').textContent='('+(people.length+1)+')'
 for(const [id,[name,role]] of [...people,['owner',['我','群主']]]){
  const b=node('div','who'),desc=node(id==='owner'?'div':'button','who-name')
  desc.append(node('b','',name),node('small','',role));b.append(face(id),desc)
  if(id!=='owner'){
   desc.append(node('span','','@'));desc.onclick=()=>mention(name)
   desc.setAttribute('aria-label','提及'+name)
   $('faces').append(face(id))
  }
  $('members').append(b)
 }
 const target=new URLSearchParams(location.search).get('to')
 if(Object.hasOwn(members,target))mention(members[target][0])
}
function insert(s,replaceAt=false){
 const t=$('draft')
 let a=t.selectionStart
 if(replaceAt&&t.value[a-1]==='@')a--
 t.setRangeText(s,a,t.selectionEnd,'end')
 $('picker').hidden=true;t.focus();change()
}
function mention(name){
 $('side').classList.remove('open')
 insert('@'+name+' ',true)
}
function picker(names){
 const p=$('picker')
 if(!p.hidden&&p.classList.contains('names')===names){p.hidden=true;return}
 p.replaceChildren();p.classList.toggle('names',names)
 for(const v of names?Object.values(members):['😀','🥹','😂','🥺','🙌','🤔','👍','❤️','☕','🌱','🐱','🎉']){
  const b=node('button','',names?v[0]+' · '+v[1]:v)
  b.type='button';b.onclick=()=>names?mention(v[0]):insert(v)
  p.append(b)
 }
 p.hidden=false
}
function quote(m){
 quoted=m;$('quoted').hidden=!m
 $('preview').textContent=m?m.name+'　'+m.body:''
 $('draft').focus()
}
function bubble(m){
 const mine=m.sender==='owner',r=node('article','row'+(mine?' mine':''))
 const col=node('div','bubbleCol'),meta=node('div','bubbleMeta')
 const who=node('b','',mine?'我':m.name)
 who.style.color=colors[m.sender]||colors.fellow
 const time=node('time','',m.at.slice(11,16));time.dateTime=m.at
 const q=node('button','','引用');q.onclick=()=>quote(m)
 meta.append(who,time,q)
 const text=node('div','bubble')
 if(m.reply)text.append(node('div','quote',m.author+'　'+m.quote))
 text.append(document.createTextNode(m.body))
 col.append(meta,text)
 const states=delivery.get(m.id)||[]
 if(states.length)col.append(node('small','delivery'+(states.some(s=>s.status==='failed')?' bad':''),
    states.map(s=>members[s.recipient][0]+' '+notices[s.status]+
      (workState[s.work]&&['answered','seen'].includes(s.status)?'（'+workState[s.work]+'）':'')).join(' · ')))
 r.append(face(m.sender),col)
 return r
}
function bottom(){
 $('stream').scrollTop=$('stream').scrollHeight;$('jump').hidden=true
}
function change(){
 $('send').disabled=sending||!$('draft').value.trim()||!ready
}
async function refresh(previous=false,own=false){
 const id=++request
 try{
  const first=messages.size?Math.min(...messages.keys()):null
  const url=previous&&first?'/messages?before='+first:'/messages'
  const r=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(10000)})
  if(!r.ok)throw Error()
  const data=await r.json()
  if(id!==request)return
  if(!Object.keys(members).length){members=data.members;roster()}
  ready=true;$('signal').className='good';$('status').textContent='本机已连接'
  $('notice').hidden=data.live&&!data.paused&&data.ac
  $('notice').textContent=!data.live?'当前仅保存群消息。用 Codex 后端并以 serve --live 启动后可接收 @ 回复。':data.paused?'实验室已暂停。消息会保存，新的 @ 通知在恢复后送达。':'等待接电，消息将保留。'
  const sig=JSON.stringify([data.messages,data.notices])
  if(!previous&&!own&&signature===sig)return
  if(!previous)signature=sig
  const stream=$('stream'),height=stream.scrollHeight,scroll=stream.scrollTop
  const stick=own||!messages.size||height-scroll-stream.clientHeight<70
  const last=messages.size?Math.max(...messages.keys()):0
  if(previous||!first||data.messages[0]?.id<=first)older=data.older
  if(!previous&&last&&data.messages[0]?.id>last+1){messages.clear();delivery.clear();older=true}
  for(const m of data.messages){messages.set(m.id,m);delivery.set(m.id,[])}
  for(const n of data.notices)delivery.get(n.message)?.push(n)
  $('older').hidden=!older;$('welcome').hidden=messages.size>0
  const fragment=document.createDocumentFragment()
  let date=''
  for(const m of [...messages.values()].sort((a,b)=>a.id-b.id)){
   if(m.at.slice(0,10)!==date){date=m.at.slice(0,10);fragment.append(node('div','day',date))}
   fragment.append(bubble(m))
  }
  $('messages').replaceChildren(fragment)
  if(previous)stream.scrollTop=scroll+stream.scrollHeight-height
  else if(stick)bottom()
  else if(data.messages.at(-1)?.id>last)$('jump').hidden=false
 }catch{
  if(id===request){ready=false;$('status').textContent='正在重连';$('signal').className=''}
 }finally{change()}
}
async function send(e){
 e.preventDefault()
 if(sending||!ready||!$('draft').value.trim())return
 sending=true;change();$('error').hidden=true
 const value=$('draft').value,ref=quoted?.id||null
 if(!retry||retry.body!==value||retry.reply!==ref)retry={body:value,reply:ref,nonce:crypto.randomUUID()}
 try{
  const r=await fetch('/messages',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify(retry),signal:AbortSignal.timeout(12000)})
  if(!r.ok)throw Error((await r.json()).error||'发送失败')
  retry=null
  if(value===$('draft').value)$('draft').value=''
  if(ref===(quoted?.id||null))quote(null)
  await refresh(false,true)
 }catch{
  $('error').hidden=false;$('error').textContent='未确认发送，内容已保留。再次发送会自动去重。'
 }finally{sending=false;change()}
}
$('membersButton').onclick=()=>$('side').classList.toggle('open')
$('closeSide').onclick=()=>$('side').classList.remove('open')
$('cancel').onclick=()=>quote(null)
$('mention').onclick=()=>picker(true)
$('emoji').onclick=()=>picker(false)
$('jump').onclick=bottom
$('older').onclick=()=>refresh(true)
$('stream').onscroll=()=>{const s=$('stream');if(s.scrollHeight-s.scrollTop-s.clientHeight<50)$('jump').hidden=true}
$('composer').onsubmit=send
$('draft').oninput=e=>{change();if(e.data==='@'&&!e.isComposing&&$('picker').hidden)picker(true)}
$('draft').onkeydown=e=>{
 if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&e.keyCode!==229)send(e)
}
document.addEventListener('click',e=>{
 if(Journal.visible()||e.target.closest('.journal-trigger,.journal'))return
 if(!e.target.closest('#picker,#mention,#emoji'))$('picker').hidden=true
 if(!e.target.closest('#side,#membersButton'))$('side').classList.remove('open')
})
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!Journal.visible()){$('picker').hidden=true;$('side').classList.remove('open')}})
async function poll(){await refresh();setTimeout(poll,document.hidden?8000:1800)}
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()})
Art.start(poll)
