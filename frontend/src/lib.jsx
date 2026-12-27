import { useEffect, useState } from 'react'
export const session = { get token() { return sessionStorage.getItem('token') }, set token(v) { v ? sessionStorage.setItem('token', v) : sessionStorage.removeItem('token') } }
export async function api(path, body, method = body ? 'POST' : 'GET') {
  const r = await fetch(path, { method, headers: { 'Content-Type': 'application/json', ...(session.token && { Authorization: 'Bearer ' + session.token }) }, body: body && JSON.stringify(body) })
  const d = await r.json().catch(() => ({}))
  if (r.status === 401 && path !== '/login') { session.token = null; location.reload() }
  if (!r.ok) throw new Error(typeof d.detail === 'string' ? d.detail : 'Request failed. Check the fields and try again.')
  return d
}
export function useApi(path, every) {
  const [state, set] = useState({}), [n, setN] = useState(0)
  useEffect(() => {
    let live = true
    const load = () => api(path).then(data => live && set({ path, data }), e => live && set({ path, error: e.message }))
    load(); const t = every && setInterval(load, every)
    return () => { live = false; clearInterval(t) }
  }, [path, n])
  return { ...(state.path === path ? state : {}), reload: () => setN(x => x + 1) }
}
export const who = id => id.startsWith('test:') ? 'Test customer' : id.startsWith('web:') ? 'Website visitor' : id
export const label = s => s === 'qa' ? 'QA' : (s || '').replaceAll('_', ' ').replace(/^./, c => c.toUpperCase())
export const DEPTS = ['technical_support', 'billing_payments', 'delivery_logistics', 'returns_refunds', 'account_management']
const tone = { Critical: 'bg-black text-white', High: 'bg-orange-100 text-orange-800', Open: 'bg-orange-600 text-white', Resolved: 'bg-green-100 text-green-800' }
export const Badge = ({ v }) => <span className={`rounded-full px-2 py-0.5 text-xs font-medium whitespace-nowrap ${tone[v] || 'bg-neutral-100 text-neutral-700'}`}>{v}</span>
export const Note = ({ q, empty }) => <p role="status" className="p-4 text-neutral-500">{q.error || (!q.data ? 'Loading…' : empty)}</p>
export function Table({ heads, rows, onRow }) {
  return <div className="card overflow-x-auto"><table className="w-full text-left"><thead className="hidden md:table-header-group border-b border-neutral-200 bg-neutral-50 text-neutral-500"><tr>{heads.map(h => <th key={h} className="px-4 py-2 font-medium">{h}</th>)}</tr></thead>
    <tbody>{rows.map((r, i) => <tr key={r.key ?? i} className="block py-2 md:table-row md:py-0 border-b border-neutral-100 hover:bg-orange-50">{r.cells.map((c, j) => <td key={j} data-label={j ? heads[j] : undefined} className="flex justify-between gap-4 break-words px-4 py-1 before:text-neutral-500 before:content-[attr(data-label)] md:table-cell md:py-3 md:before:hidden">{j === 0 && onRow ? <button className="text-left font-medium hover:text-orange-700 cursor-pointer" onClick={() => onRow(r.key)}>{c}</button> : c}</td>)}</tr>)}</tbody></table></div>
}
