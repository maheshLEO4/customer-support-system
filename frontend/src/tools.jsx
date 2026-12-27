import { useEffect, useRef, useState } from 'react'
import { api, useApi, label, Badge, Note, Table } from './lib'
import { Bubble } from './tickets'
const SAMPLES = ['How do I reset my password?', 'How do I track my order?', 'Can I get a refund on a digital product?', 'I was charged twice for my order', 'My package says delivered but I never got it', 'My product arrived broken, I need a replacement', 'My account is locked and the reset doesn’t work', 'The website crashes at checkout', 'Do you offer gift wrapping?', 'I want to talk to a human']
const STEPS = ['triage', 'context', 'resolution', 'response', 'qa', 'route']
function useLog() {
  const [log, set] = useState([])
  useEffect(() => {
    let last = 0, live = true, t
    const poll = async () => {
      try { const d = await api('/admin/logs?after=' + last); if (live && d.length) { last = d.at(-1).n; set(x => [...x, ...d].slice(-200)) } } catch {}
      if (live) t = setTimeout(poll, 700)
    }
    poll(); return () => { live = false; clearTimeout(t) }
  }, [])
  return log
}
function Log({ items, empty = 'No activity yet. Send a test message to see it here.' }) {
  const end = useRef()
  useEffect(() => { end.current.scrollTop = end.current.scrollHeight }, [items.length])
  return <div ref={end} className="card h-80 overflow-y-auto p-3">{!items.length && <p className="text-neutral-500">{empty}</p>}
    {items.map(e => <p key={e.n} className="enter flex gap-3 border-b border-neutral-100 py-1"><time className="text-neutral-400">{new Date(e.t * 1000).toLocaleTimeString()}</time><b className="w-20 shrink-0">{label(e.agent)}</b><span className="min-w-0 break-words">{e.detail}</span></p>)}</div>
}
export function TestChat() {
  const log = useLog(), [msgs, set] = useState([]), [text, setText] = useState(''), [busy, setBusy] = useState(false), cid = useRef(null)
  const mine = log.filter(e => !cid.current || e.cid === cid.current), seen = busy ? mine.slice(mine.findLastIndex(e => e.agent === 'received')) : mine
  const send = async e => {
    e.preventDefault(); const message = text; setText(''); setBusy(true); set(m => [...m, { role: 'customer', body: message }])
    cid.current ||= crypto.randomUUID()
    try { const d = await api('/admin/chat', { message, conversation_id: cid.current }); set(m => [...m, { role: 'support', body: d.reply }]) } catch (x) { set(m => [...m, { role: 'support', body: x.message }]) }
    setBusy(false)
  }
  return <><button className="ghost" onClick={() => { cid.current = null; set([]) }}>New chat</button><ol className="card grid grid-cols-3 p-2 md:flex">{STEPS.map(s => <li key={s} className={`flex-1 border-b-4 p-2 text-center transition-colors duration-300 ${seen.some(e => e.agent === s) ? 'border-orange-600 font-medium' : 'border-neutral-200 text-neutral-400'}`}>{label(s)}</li>)}</ol>
    <div className="grid gap-4 lg:grid-cols-2"><section className="card flex h-80 flex-col"><div className="flex flex-1 flex-col gap-2 overflow-y-auto p-3">{msgs.map((m, i) => <Bubble key={i} {...m} />)}{busy && <p className="animate-pulse text-neutral-500">Agents are working…</p>}</div>
      <select aria-label="Sample questions" className="m-2 !w-auto" value="" onChange={e => setText(e.target.value)}><option value="">Sample questions…</option>{SAMPLES.map(s => <option key={s}>{s}</option>)}</select>
      <form onSubmit={send} className="flex gap-2 border-t border-neutral-200 p-2"><input aria-label="Test message" placeholder="Write as a customer" required value={text} onChange={e => setText(e.target.value)} /><button className="btn" disabled={busy}>Send</button></form></section><Log items={mine} /></div></>
}
export function Email() {
  const q = useApi('/admin/mail', 5000), log = useLog(), [to, setTo] = useState(''), [msg, setMsg] = useState('')
  const run = async (path, body, done) => { setMsg('Working…'); try { await api(path, body, 'POST'); setMsg(done); q.reload() } catch (e) { setMsg(e.message) } }
  if (!q.data) return <Note q={q} />
  const { running, address, allowed } = q.data
  return <><section className="card space-y-3 p-4"><div className="flex flex-wrap items-center gap-3"><Badge v={running ? 'Listening' : 'Stopped'} /><span className="flex-1">{address || 'No Gmail address configured'}. Auto-replies to: {allowed || 'nobody'}</span>
    <button className={running ? 'ghost' : 'btn'} onClick={() => run('/admin/mail/' + (running ? 'stop' : 'start'), undefined, running ? 'Listener stopped' : 'Listener started')}>{running ? 'Stop listener' : 'Start listener'}</button></div>
    <form className="flex gap-2" onSubmit={e => { e.preventDefault(); run('/admin/mail-test', { to }, 'Test email sent') }}><input type="email" required aria-label="Test recipient" placeholder="Send a test email to" value={to} onChange={e => setTo(e.target.value)} /><button className="ghost">Send test email</button></form><p role="status">{msg}</p></section>
    <Log items={log.filter(e => e.agent === 'email' || e.cid === 'mail')} empty="No email activity yet. Start the listener or send a test email." /></>
}
export function Faq() {
  const q = useApi('/admin/faq'), [edit, setEdit] = useState(null), [find, setFind] = useState(''), [err, setErr] = useState('')
  if (!q.data) return <Note q={q} />
  const { items, categories } = q.data
  const save = async e => { e.preventDefault(); const { id, ...body } = edit; try { await api('/admin/faq' + (id ? '/' + id : ''), body, id ? 'PUT' : 'POST'); setEdit(null); setErr(''); q.reload() } catch (x) { setErr(x.message) } }
  const field = (k, El = 'input', opts) => <label className="block">{label(k)}<El required={k !== 'tags'} rows={El === 'textarea' ? 4 : undefined} value={edit[k]} onChange={e => setEdit({ ...edit, [k]: e.target.value })}>{opts?.map(o => <option key={o}>{o}</option>)}</El></label>
  return <><div className="flex gap-2"><input aria-label="Search FAQs" placeholder="Search FAQs" value={find} onChange={e => setFind(e.target.value)} /><button className="btn" onClick={() => setEdit({ category: categories[0], priority: 'Medium', question: '', answer: '', tags: '' })}>Add FAQ</button></div>
    {edit && <form onSubmit={save} className="card enter space-y-2 border-orange-600 p-4">{field('question')}{field('answer', 'textarea')}<div className="grid gap-2 sm:grid-cols-3">{field('category', 'select', categories)}{field('priority', 'select', ['Low', 'Medium', 'High', 'Critical'])}{field('tags')}</div>{err && <p role="alert" className="text-red-700">{err}</p>}<button className="btn mr-2">Save FAQ</button><button type="button" className="ghost" onClick={() => setEdit(null)}>Cancel</button></form>}
    <Table heads={['Question', 'Answer', 'Category', 'Priority']} onRow={id => { setEdit(items.find(f => f.id === id)); scrollTo(0, 0) }} rows={items.filter(f => Object.values(f).join(' ').toLowerCase().includes(find.toLowerCase())).map(f => ({ key: f.id, cells: [f.question, f.answer, label(f.category), <Badge v={f.priority} />] }))} /></>
}
export function Activity() {
  const q = useApi('/admin/audit', 8000)
  return q.data?.length ? <Table heads={['Time', 'Who', 'Action', 'Record']} rows={q.data.map(a => ({ cells: [new Date(a.at).toLocaleString(), a.actor, label(a.action), a.target] }))} /> : <Note q={q} empty="No activity recorded yet." />
}
