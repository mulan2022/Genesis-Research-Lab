'use strict'
const Journal=(()=>{
 const tone={phd:'#6ee4c0',phdb:'#ff9eb0',mentor:'#a5b4ff',review:'#c4a1ff',strategy:'#ffb581',user:'#7fcffa',memory:'#a8d7a2'}
 const phase={question:'研究追问',strategy:'战略评议',proposal:'研究方案',gate:'导师立项',execute:'研究执行',review:'独立审稿',challenge:'组会互问',response:'组会回应',meeting:'组会纪要',memory:'研究记忆',draft:'论文草稿'}
 function make(tag,cls,text){
  const node=document.createElement(tag)
  if(cls)node.className=cls
  if(text!=null)node.textContent=text
  return node
 }
 function trigger(id,person,cls){
  const b=make('button',cls+' journal-trigger')
  b.type='button'
  b.title='查看'+person[0]+'的个人手记'
  b.setAttribute('aria-label',b.title)
  b.setAttribute('aria-haspopup','dialog')
  b.dataset.member=id
  b.style.setProperty('--ink',tone[id])
  b.onclick=()=>open(id,person,b)
  return b
 }
 function avatar(id,person){
  const b=trigger(id,person,'pic'),canvas=make('canvas')
  Art.avatar(canvas,id)
  b.append(canvas)
  return b
 }
 function field(target,label,value,cls=''){
  if(!value)return
  const box=make('div','note-field '+cls)
  box.append(make('h3','',label),make('p','',value))
  target.append(box)
 }
 function entry(c,expanded){
  const r=c.reflection,own=Object.keys(r).length>0
  const box=make('details','note-entry'),top=make('summary'),meta=make('div','note-meta')
  const date=make('time','',c.at.slice(5,10).replace('-','/')+' '+c.at.slice(11,16))
  date.dateTime=c.at;date.title=c.at.slice(0,10)
  meta.append(make('b','',phase[c.phase]||c.phase),make('span',own?'self-note':'',own?'本人复盘':'回执摘录'),date)
  top.append(meta,make('p','note-preview',r.experience||c.summary))
  const body=make('div','note-body')
  let built=false
  function fill(){
   if(built)return
   built=true
   field(body,'我的经历',r.experience)
   field(body,'判断依据',r.lesson)
   field(body,'待验证的想法',r.idea,'note-idea')
   const source=own?make('details','note-source'):body
   if(own)source.append(make('summary','','查看阶段回执摘录'))
   field(source,'阶段记录',c.summary)
   field(source,'证据与观察',c.evidence)
   field(source,'局限',c.limits)
   field(source,'后续计划',c.followup)
   if(own)body.append(source)
  }
  box.append(top,body)
  box.ontoggle=()=>{if(box.open)fill()}
  if(expanded){fill();box.open=true}
  return box
 }
 const dialog=make('dialog','journal')
 dialog.setAttribute('aria-labelledby','note-title')
 document.body.append(dialog)
 let pending
 dialog.addEventListener('close',()=>{pending?.abort();dialog.replaceChildren()})
 dialog.onclick=e=>{
  if(e.target===dialog&&e.clientX<dialog.getBoundingClientRect().left)dialog.close()
 }
 async function open(id,[name,role],opener){
  pending?.abort()
  const controller=pending=new AbortController()
  dialog.style.setProperty('--ink',tone[id])
  const head=make('div','note-head'),pic=make('canvas'),who=make('div','space')
  Art.avatar(pic,id)
  const title=make('h2','',name+'的个人手记')
  title.id='note-title'
  const caption=make('small','',role)
  who.append(title,caption)
  const close=make('button','note-close','×')
  close.setAttribute('aria-label','关闭个人手记')
  close.onclick=()=>dialog.close()
  head.append(pic,who,close)
  const tools=make('div','note-tools'),stream=make('div','note-stream')
  stream.tabIndex=0
  stream.setAttribute('aria-label','手记内容')
  stream.append(make('p','note-empty','正在翻阅手记…'))
  dialog.replaceChildren(head,tools,stream)
  if(!dialog.open){
   dialog.showModal()
   dialog.onclose=()=>{
    const next=opener.isConnected?opener:document.querySelector('.journal-trigger[data-member="'+id+'"]')
    next?.focus({preventScroll:true})
   }
  }
  close.focus({preventScroll:true})
  try{
   const res=await fetch('/journal/'+encodeURIComponent(id),{
    headers:{'X-Genesis-View':'journal'},cache:'no-store',
    signal:AbortSignal.any([controller.signal,AbortSignal.timeout(10000)])
   })
   if(!res.ok)throw Error()
   const {entries}=await res.json()
   if(controller.signal.aborted)return
   const rounds=[...new Set(entries.map(c=>c.round))]
   caption.textContent=role+'　·　'+rounds.length+' 轮　·　'+entries.length+' 条记录'
   if(!entries.length){
    stream.replaceChildren(make('p','note-empty','还没有手记。完成研究阶段后，新的记录会出现在这里。'))
    return
   }
   const search=make('input'),round=make('select'),only=make('button','note-only','只看本人复盘')
   search.type='search';search.placeholder='搜索经历、方法或想法'
   search.onkeydown=e=>{
    if(e.key==='Escape'&&!e.isComposing){e.preventDefault();e.stopPropagation();dialog.close()}
   }
   search.setAttribute('aria-label','搜索手记')
   round.setAttribute('aria-label','筛选手记轮次')
   round.append(new Option('全部轮次',''))
   for(const n of rounds)round.append(new Option('第 '+n+' 轮',n))
   only.setAttribute('aria-pressed','false')
   const count=make('small')
   count.setAttribute('role','status')
   tools.append(search,round,only,count)
   const index=entries.map(c=>[phase[c.phase],c.summary,c.evidence,c.limits,c.followup,...Object.values(c.reflection)].join(' ').toLowerCase())
   function render(){
    const query=search.value.trim().toLowerCase()
    const rows=entries.filter((c,i)=>
     (!round.value||round.value===String(c.round))&&
     (only.getAttribute('aria-pressed')!=='true'||Object.keys(c.reflection).length)&&index[i].includes(query))
    count.textContent=rows.length+' 条 · 最新在前'
    const list=document.createDocumentFragment()
    let last
    for(const [i,c] of rows.entries()){
     if(last!==c.round){
      last=c.round
      list.append(make('h3','note-round','第 '+last+' 轮'))
     }
     list.append(entry(c,i===0))
    }
    if(!rows.length){
     const reset=make('button','note-reset','清除筛选')
     reset.onclick=()=>{search.value='';round.value='';only.setAttribute('aria-pressed','false');render();search.focus()}
     list.append(make('p','note-empty','没有符合条件的手记。'),reset)
    }
    stream.replaceChildren(list)
    stream.scrollTop=0
   }
   search.oninput=round.onchange=render
   only.onclick=()=>{only.setAttribute('aria-pressed',String(only.getAttribute('aria-pressed')!=='true'));render()}
   render()
  }catch{
   if(controller.signal.aborted)return
   const retry=make('button','note-reset','重新读取')
   retry.onclick=()=>open(id,[name,role],opener)
   stream.replaceChildren(make('p','note-empty','暂时无法读取手记，请检查本机实验室连接。'),retry)
  }
 }
 return {trigger,avatar,visible:()=>dialog.open}
})()
