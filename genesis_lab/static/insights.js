'use strict'
const $ = id => document.getElementById(id)
const number = n => n.toLocaleString('zh-CN')
const labels = {complete:'已完成', revise:'待修订', stop:'停止', incomplete:'未结案', approve:'通过', record:'记录'}
const fields = {summary:'摘要', evidence:'证据', limits:'局限', sources:'来源', alerts:'直报', helpers:'分身任务', next:'下一步'}
const tabs = ['overview','search','replay','audit']
let rounds = [], phases = {}, warnings = [], records = [], filtered = [], shown = 0
let current = [], index = 0, timer = null, imported = null
function el(tag, text, cls) {
  const node = document.createElement(tag)
  if (text != null) node.textContent = text
  if (cls) node.className = cls
  return node
}
function button(fn) {
  const node = el('button', null, 'row')
  node.onclick = fn
  return node
}
function options(id, entries) {
  const select = $(id), old = select.value
  select.replaceChildren(...entries.map(([value, name]) => new Option(name, value)))
  if (entries.some(([v]) => v === old)) select.value = old
}
function duration(seconds) {
  if (seconds == null) return '时间未知'
  const n = Math.round(seconds)
  return [Math.floor(n/3600),Math.floor(n/60)%60,n%60].map(x => String(x).padStart(2,'0')).join(':')
}
function bar(value, max, partial = false) {
  const track = el('span', null, 'track'), fill = el('span', null, partial ? 'fill partial' : 'fill')
  fill.style.width = (max ? value / max * 100 : 0) + '%'
  track.append(fill)
  return track
}
function overview() {
  const people = new Map()
  let counted = 0, total = 0
  for (const {step:s} of records) {
    if (!s.usage) continue
    counted++
    if (!people.has(s.role)) people.set(s.role, {role:s.role,name:s.name,input:0,output:0,cached:0,count:0})
    const p = people.get(s.role)
    p.count++
    for (const k of ['input','output','cached']) p[k] += s.usage[k]
    p.total = p.input + p.output
    p.fresh = p.total - p.cached
    total += s.usage.input + s.usage.output
  }
  const issues = rounds.reduce((n,r) => n + r.issues.length, warnings.length)
  $('totals').replaceChildren()
  for (const [name,value,target] of [
    ['研究轮次',number(rounds.length),'replay'], ['公开回执',number(records.length),'search'],
    ['已记录 Token',counted ? number(total) : '暂无记录','overview'], ['需查看的项目',number(issues),'audit']
  ]) {
    const link = el('a',name, target === 'audit' && issues ? 'card warn' : 'card')
    link.href = '#' + target
    link.append(el('strong',value))
    $('totals').append(link)
  }
  $('coverage').textContent = '用量覆盖 ' + counted + ' / ' + records.length + ' 份回执。按角色汇总，缓存已含在输入中。缺失值不计入，群聊用量不在内。'
  const metric = $('metric').value
  const ranks = [...people.values()].sort((a,b) => b[metric]-a[metric])
  $('ranks').replaceChildren()
  if (!counted) $('ranks').append(el('p','尚无可用的 Token 记录。离线示例不会调用模型。'))
  ranks.forEach((p,i) => {
    const row = button(() => {
      clearSearch()
      $('who').value = p.role
      location.hash = 'search'
    })
    const line = el('span',null,'line')
    line.append(el('span',String(i+1).padStart(2,'0'),'mono ok'), el('strong',p.name),
                el('span',p.count + ' 份','sub'), el('span',number(p[metric]),'mono'))
    row.append(line, bar(p[metric],ranks[0][metric]), el('span',
      '输入 ' + number(p.input) + '　其中缓存 ' + number(p.cached) + '　输出 ' + number(p.output),'sub'))
    $('ranks').append(row)
  })
  const sorted = rounds.slice()
  if ($('order').value === 'longest') sorted.sort((a,b) => (b.seconds ?? -1)-(a.seconds ?? -1))
  const longest = sorted.reduce((n,r) => Math.max(n,r.seconds ?? 0),0)
  $('times').replaceChildren()
  for (const r of sorted) {
    const row = button(() => replay(r))
    const line = el('span',null,'line')
    line.append(el('strong','第 ' + r.number + ' 轮'),el('span',labels[r.state],'sub'),
                el('span',(r.partial ? '部分 ' : '') + duration(r.seconds),'mono'))
    row.append(line,bar(r.seconds,longest,r.partial))
    $('times').append(row)
  }
}

function clearSearch() {
  for (const id of ['query','who','phase','which']) $(id).value = ''
}
function search() {
  const q = $('query').value.trim().toLowerCase()
  filtered = []
  for (const {r,step:s,lines} of records) {
    if (($('who').value && $('who').value !== s.role) ||
        ($('phase').value && $('phase').value !== s.phase) ||
        ($('which').value && $('which').value !== String(r.number))) continue
    const hit = lines.find(([,v]) => v.toLowerCase().includes(q))
    if (hit) filtered.push({r,s,hit,q})
  }
  shown = 0
  $('matches').textContent = '找到 ' + filtered.length + ' 份公开回执 · 选择一条查看原文和前后协作过程'
  $('results').replaceChildren()
  more()
}
function more() {
  for (const {r,s,hit:[label,text],q} of filtered.slice(shown,shown+25)) {
    const row = button(() => replay(r, s))
    const line = el('span',null,'line')
    line.append(el('strong','第 ' + r.number + ' 轮 · ' + s.name),el('span',phases[s.phase] + ' / ' + label,'ok'),
                el('span',s.at?.slice(0,10),'mono'))
    const pos = text.toLowerCase().indexOf(q)
    const a = Math.max(0,pos-55), b = pos + q.length + 125
    const snippet = el('p',(a ? '…' : '') + text.slice(a,pos))
    if (q) snippet.append(el('mark',text.slice(pos,pos+q.length)))
    snippet.append(text.slice(pos+q.length,b) + (b < text.length ? '…' : ''))
    row.append(line,snippet)
    $('results').append(row)
    shown++
  }
  $('more').hidden = shown >= filtered.length
}

function replay(r, step) {
  $('round').value = String(r.number)
  if (location.hash !== '#replay') history.pushState(null,'','#replay')
  view(step)
  $('replay').scrollIntoView({block:'start'})
}
function stop() {
  clearInterval(timer)
  timer = null
  $('play').textContent = '播放'
}
function showReplay(step) {
  stop()
  const r = rounds.find(x => String(x.number) === $('round').value)
  current = r ? r.steps : imported?.steps || []
  $('player').hidden = !current.length
  $('replayNote').textContent = r
    ? labels[r.state] + ' · ' + (r.partial ? '部分时段 ' : '') + duration(r.seconds) +
      ' · 按回执完成时间排序，同秒按阶段编号排列。' + (current.length ? '' : '本轮没有有效回执。')
    : imported ? imported.name + ' · 仅在本页读取，按日志顺序展示对外发言，未发送消息的步骤也会保留。'
               : '可从本机选择 events.jsonl，仅在浏览器中读取。'
  $('rail').replaceChildren()
  if (!current.length) return
  current.forEach((s,i) => {
    const row = button(() => { stop(); frame(i) })
    row.append(el('strong',s.name),el('span',s.label || phases[s.phase],'sub'))
    $('rail').append(row)
  })
  $('seek').max = current.length-1
  frame(Math.max(0,current.indexOf(step)))
}
function frame(i) {
  index = Math.max(0,Math.min(current.length-1,i))
  const s = current[index], detail = $('detail'), rail = $('rail')
  $('seek').value = index
  $('position').textContent = (index+1) + ' / ' + current.length
  $('prev').disabled = index === 0
  $('next').disabled = index === current.length-1
  $('play').disabled = current.length < 2
  if ($('next').disabled) stop()
  rail.querySelector('[aria-current]')?.removeAttribute('aria-current')
  const active = rail.children[index]
  active.setAttribute('aria-current','step')
  rail.scrollTop += active.getBoundingClientRect().top - rail.getBoundingClientRect().top - (rail.clientHeight-active.offsetHeight)/2
  detail.replaceChildren(el('h2',s.name + ' · ' + (s.label || phases[s.phase])))
  const meta = [s.at?.replace('T',' ') || '时间未知']
  if (s.report) meta.push('阶段耗时 ' + duration(s.seconds),labels[s.report.decision])
  if (s.usage) meta.push(number(s.usage.input+s.usage.output) + ' Token')
  detail.append(el('p',meta.join('　·　'),'sub'))
  if (!s.report) {
    detail.append(el('p',s.send || '未发送消息'))
    return
  }
  if (s.phase === 'response') {
    const peer = current.find(x => x.phase === 'challenge' && x.role !== s.role)
    if (peer) detail.append(el('h3',peer.name + ' 的提问'),el('p',peer.report.summary),el('h3','回应'))
  }
  detail.append(el('p',s.report.summary))
  for (const [key,label] of Object.entries(fields)) {
    if (key === 'summary' || !s.report[key].length) continue
    detail.append(el('h3',label))
    for (const text of [s.report[key]].flat()) detail.append(el('p',text))
  }
}
async function importLog() {
  const file = $('file').files[0]
  if (!file) return
  stop()
  try {
    if (file.size > 8*1024*1024) throw Error()
    const steps = []
    for (const line of (await file.text()).split(/\r?\n/)) {
      if (!line.trim()) continue
      const e = JSON.parse(line)
      if (!e.answer) continue
      if (![0,1].includes(e.seat) || !Number.isInteger(e.tick) || typeof e.answer.send !== 'string'
          || typeof e.at !== 'string' || typeof e.phase !== 'string' || steps.length >= 2000) throw Error()
      steps.push({name:'工位 ' + (e.seat+1),label:'第 ' + e.tick + ' 步 · ' + e.phase,at:e.at,send:e.answer.send})
    }
    if (!steps.length) throw Error()
    imported = {name:file.name, steps}
    roundChoices()
    $('round').value = 'imported'
    showReplay()
  } catch {
    $('replayNote').textContent = '导入失败。请选择含有双人工位答复的 events.jsonl，最多 8 MB、2,000 步。'
  }
  $('file').value = ''
}
function roundChoices() {
  const choices = rounds.map(r => [String(r.number),'第 ' + r.number + ' 轮'])
  options('which',[['','全部轮次'],...choices])
  if (imported) choices.push(['imported','本地日志'])
  options('round',choices)
  $('round').hidden = !choices.length
}
function audit() {
  const checks = $('checks')
  checks.replaceChildren(...warnings.map(w => el('p',w,'warn')))
  for (const r of rounds) {
    if ($('onlyIssues').checked && !r.issues.length) continue
    const row = button(() => replay(r)), line = el('span',null,'line')
    const verdict = r.issues.length ? r.issues.length + ' 项需查看' : r.state === 'incomplete' ? '待结案' : '未发现异常'
    line.append(el('strong','第 ' + r.number + ' 轮'),el('span',verdict,r.issues.length ? 'warn' : 'ok'))
    const stamp = r.verified == null ? '无可比对指纹' : r.verified ? '送审指纹一致' : '送审指纹不符'
    row.append(line,el('span',r.backend + ' · ' + r.steps.length + ' 份回执 · ' + r.files + ' 个公开文件 · ' + stamp,'sub'))
    for (const issue of r.issues) row.append(el('p',issue,'warn'))
    checks.append(row)
  }
  if (!checks.childElementCount) checks.append(el('p','暂无符合条件的记录。'))
}
function view(step) {
  stop()
  const tab = tabs.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'overview'
  for (const id of tabs) $(id).hidden = id !== tab
  for (const a of document.querySelectorAll('.switch a')) {
    if (a.hash === '#' + tab) a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  }
  if (tab === 'search') search()
  if (tab === 'replay') showReplay(step)
  if (tab === 'audit') audit()
}
async function refresh() {
  $('refresh').disabled = true
  stop()
  try {
    const response = await fetch('/insights/data',{headers:{'X-Genesis-View':'insights'}})
    if (!response.ok) throw Error()
    const data = await response.json()
    rounds = data.rounds
    warnings = data.warnings
    phases = data.phases
    records = rounds.flatMap(r => r.steps.map(step => ({r, step,lines:[
      ...Object.entries(fields).flatMap(([key,label]) => [step.report[key]].flat().map(v => [label,v])),
      ['研究员',step.name],['阶段',phases[step.phase]],['决定',labels[step.report.decision]]
    ]})))
    const people = new Map()
    for (const {step:s} of records) if (!people.has(s.role)) people.set(s.role,s.name)
    options('who',[['','全部研究员'],...people])
    options('phase',[['','全部阶段'],...Object.entries(phases)])
    roundChoices()
    overview()
    $('dashboard').hidden = false
    $('notice').textContent = rounds.length || warnings.length ? '' : '尚无历史轮次。首份研究回执生成后，刷新即可查看。'
    $('sync').textContent = new Date().toLocaleTimeString('zh-CN') + ' 更新'
    view()
  } catch {
    $('notice').textContent = '未能读取最新记录。请检查本机服务后刷新。' + ($('dashboard').hidden ? '' : '下方保留上次读取的结果。')
  } finally {
    $('refresh').disabled = false
  }
}
$('refresh').onclick = refresh
$('metric').onchange = $('order').onchange = overview
$('onlyIssues').onchange = audit
for (const id of ['query','who','phase','which']) $(id).oninput = search
$('clear').onclick = () => { clearSearch(); search() }
$('more').onclick = more
$('file').onchange = importLog
$('round').onchange = () => showReplay()
$('prev').onclick = () => { stop(); frame(index-1) }
$('next').onclick = () => { stop(); frame(index+1) }
$('seek').oninput = () => { stop(); frame(Number($('seek').value)) }
$('play').onclick = () => {
  if (timer) return stop()
  if (index === current.length-1) frame(0)
  $('play').textContent = '暂停'
  timer = setInterval(() => frame(index+1),3500)
}
window.addEventListener('hashchange',() => view())
window.addEventListener('pagehide',stop)
refresh()
