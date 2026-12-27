import { useEffect, useState } from 'react'
import { api, useApi, label, DEPTS, who, Badge, Note, Table } from './lib'
const go = h => { location.hash = h }
const rows = list => list.map(t => ({ key: t.ticket_id, cells: [t.subject, who(t.customer_id), label(t.department), <Badge v={t.priority} />, <Badge v={t.status} />, new Date(t.created_at).toLocaleString()] }))
const heads = ['Subject', 'Customer', 'Department', 'Priority', 'Status', 'Created']
export function Overview() {
  const fb = useApi('/admin/feedback', 15000), rated = fb.data || []
  const q = useApi('/admin/tickets', 10000), all = q.data || [], open = all.filter(t => !['Resolved', 'Closed'].includes(t.status))
  const stats = [['Unresolved', open.length], ['New', open.filter(t => t.status === 'Open').length], ['High or critical', open.filter(t => ['High', 'Critical'].includes(t.priority)).length], ['Waiting on customer', open.filter(t => t.status === 'Pending Customer').length]]
  if (!q.data) return <Note q={q} />
  return <><dl className="card grid grid-cols-2 lg:grid-cols-4">{stats.map(([k, v]) => <div key={k} className="p-4"><dt className="text-neutral-500">{k}</dt><dd className="text-2xl font-semibold">{v}</dd></div>)}</dl>
    <h2 className="font-semibold">Department queues</h2>
    <Table heads={['Queue', 'Unresolved']} onRow={d => go('tickets/' + d)} rows={DEPTS.map(d => ({ key: d, cells: [label(d), open.filter(t => t.department === d).length] }))} />
    <h2 className="font-semibold">Recent tickets</h2><Table heads={heads} rows={rows(all.slice(0, 8))} onRow={id => go('ticket/' + id)} />
    <p className="text-neutral-500">Counts cover the latest 100 tickets.</p>
    <h2 className="font-semibold">Customer feedback {rated.length > 0 && `(${(rated.reduce((n, r) => n + r.stars, 0) / rated.length).toFixed(1)} of 5 from ${rated.length})`}</h2>
    {rated.length ? <Table heads={['Rating', 'Comment', 'When']} rows={rated.slice(0, 8).map((r, i) => ({ key: i, cells: [<span className="text-orange-600">{'★'.repeat(r.stars) + '☆'.repeat(5 - r.stars)}</span>, r.comment || 'No comment', new Date(r.at).toLocaleString()] }))} /> : <p className="text-neutral-500">No ratings yet.</p>}</>
}
export function Tickets({ dept = '' }) {
  const [f, set] = useState({ department: dept, status: '', q: '' })
  const q = useApi('/admin/tickets?' + new URLSearchParams(f), 10000)
  const pick = (k, all, opts) => <select aria-label={all} value={f[k]} onChange={e => set({ ...f, [k]: e.target.value })}><option value="">{all}</option>{opts.map(o => <option key={o} value={o}>{label(o)}</option>)}</select>
  return <><div className="grid gap-2 sm:grid-cols-3"><input aria-label="Search tickets" placeholder="Search tickets" value={f.q} onChange={e => set({ ...f, q: e.target.value })} />{pick('department', 'All departments', DEPTS)}{pick('status', 'All statuses', ['Open', 'Assigned', 'In Progress', 'Pending Customer', 'Pending Internal Team', 'Resolved', 'Closed'])}</div>
    {q.data?.length ? <Table heads={heads} rows={rows(q.data)} onRow={id => go('ticket/' + id)} /> : <Note q={q} empty="No tickets match these filters." />}</>
}
export const Bubble = ({ role, body }) => <div className={`enter max-w-[85%] whitespace-pre-wrap break-words rounded-lg px-3 py-2 ${role === 'customer' ? 'self-start border border-neutral-200 bg-neutral-100' : 'self-end bg-neutral-900 text-white'}`}>{body}</div>
function Draft({ id, onSend, onEdit }) {
  const [d, set] = useState(null), [busy, setBusy] = useState(false)
  const load = async fresh => { set(null); try { set(await api(`/admin/tickets/${id}/draft?fresh=${fresh}`, undefined, 'POST')) } catch (e) { set({ error: e.message }) } }
  useEffect(() => { load(false) }, [])
  return <div className="card enter m-3 border-orange-600 p-3"><h3 className="font-semibold">AI draft (not sent)</h3>
    <p className="my-2 whitespace-pre-wrap break-words">{!d ? 'Writing a draft…' : d.error || d.draft}</p>
    {d?.warning && <p className="mb-2 text-red-700">Check before sending: {d.warning}</p>}
    <div className="flex flex-wrap gap-2">{d?.draft && <><button className="btn" disabled={busy} onClick={async () => { setBusy(true); await onSend(d.draft); setBusy(false) }}>Accept and send</button><button className="ghost" onClick={() => onEdit(d.draft)}>Rewrite</button></>}{d && <button className="ghost" onClick={() => load(true)}>New draft</button>}</div></div>
}
export function Ticket({ id }) {
  const agents = useApi('/admin/agents').data || []
  const q = useApi('/admin/tickets/' + id, 5000), [text, setText] = useState(''), [mode, setMode] = useState('reply'), [err, setErr] = useState('')
  const t = q.data
  if (!t) return <Note q={q} />
  const act = async (body, clear) => { try { await api('/admin/tickets/' + id, body); clear?.(''); setErr(''); q.reload() } catch (e) { setErr(e.message) } }
  return <div className="grid gap-4 lg:grid-cols-[1fr_18rem]">
    <section className="card flex min-w-0 flex-col"><h2 className="border-b border-neutral-200 p-4 font-semibold">{t.subject}</h2>
      <div className="flex max-h-[55vh] flex-col gap-3 overflow-y-auto p-4">{t.messages.map((m, i) => <Bubble key={i} {...m} />)}</div>
      {!['Resolved', 'Closed'].includes(t.status) && t.messages.at(-1)?.role === 'customer' || t.status === 'Open' ? <Draft key={t.messages.length} id={id} onSend={reply => act({ reply })} onEdit={v => { setMode('reply'); setText(v) }} /> : null}
      <form className={`border-t border-neutral-200 p-3 ${mode === 'note' ? 'bg-orange-50' : ''}`} onSubmit={e => { e.preventDefault(); act({ [mode]: text }, setText) }}>
        <div className="mb-2 flex gap-3">{[['reply', 'Reply to customer'], ['note', 'Internal note']].map(([m, n]) => <button type="button" key={m} onClick={() => setMode(m)} className={`border-b-2 pb-1 cursor-pointer ${mode === m ? 'border-orange-600 font-medium' : 'border-transparent'}`}>{n}</button>)}</div>
        <textarea aria-label="Message" rows="3" required value={text} onChange={e => setText(e.target.value)} />
        <button className="btn mt-2">{mode === 'note' ? 'Add note' : 'Send reply'}</button></form></section>
    <aside className="card h-fit space-y-3 p-4"><div className="flex gap-2"><Badge v={t.status} /><Badge v={t.priority} /></div>
      <p className="break-all"><b>Customer</b><br />{who(t.customer_id)}</p><p><b>Department</b><br />{label(t.department)}</p><p className="break-all text-neutral-500">{t.ticket_id}</p>
      <select aria-label="Change status" value="" onChange={e => act({ status: e.target.value })}><option value="">Change status</option>{t.next.map(s => <option key={s}>{s}</option>)}</select>
      <select aria-label="Assign to" value="" onChange={e => act({ assignee: e.target.value })}><option value="">Assign to…</option>{agents.map(a => <option key={a}>{a}</option>)}</select>
      <p><b>Assigned to</b><br />{t.history.filter(h => h.startsWith('assign: ')).at(-1)?.slice(8) || 'Nobody yet'}</p>
      {err && <p role="alert" className="text-red-700">{err}</p>}
      <h3 className="font-semibold">History</h3>{t.history.map((h, i) => <p key={i} className="border-l-2 border-orange-600 pl-2 break-words">{h}</p>)}</aside></div>
}
