import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { api, session, label } from './lib'
import { Overview, Tickets, Ticket } from './tickets'
import { TestChat, Email, Faq, Activity } from './tools'
import './index.css'
const saved = localStorage.getItem('theme')
document.documentElement.classList.toggle('dark', saved ? saved === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches)
function Theme() {
  const [dark, set] = useState(document.documentElement.classList.contains('dark'))
  const flip = () => { document.documentElement.classList.toggle('dark', !dark); localStorage.setItem('theme', dark ? 'light' : 'dark'); set(!dark) }
  return <button className="ghost" onClick={flip}>{dark ? 'Light mode' : 'Dark mode'}</button>
}
const NAV = [['overview', 'Overview', Overview], ['tickets', 'Tickets', Tickets], ['chat', 'Test chat', TestChat], ['faq', 'FAQ', Faq], ['email', 'Email', Email], ['activity', 'Activity log', Activity]]
function Login({ done }) {
  const [err, setErr] = useState('')
  const submit = async e => { e.preventDefault(); try { const d = await api('/login', Object.fromEntries(new FormData(e.target))); if (d.role === 'customer') throw new Error('This console is for support staff.'); session.token = d.token; done() } catch (x) { setErr(x.message) } }
  return <main className="grid min-h-screen place-items-center bg-black p-4"><form onSubmit={submit} className="card enter w-full max-w-sm space-y-3 border-t-4 border-t-orange-600 p-6"><h1 className="text-xl font-semibold">Sign in to Support desk</h1><input name="email" type="email" required placeholder="Email" aria-label="Email" /><input name="password" type="password" required placeholder="Password" aria-label="Password" /><button className="btn w-full">Sign in</button><p role="alert" className="text-red-700">{err}</p></form></main>
}
function App() {
  const [hash, set] = useState(location.hash.slice(1)), [authed, setAuthed] = useState(!!session.token)
  useEffect(() => { const f = () => set(location.hash.slice(1)); addEventListener('hashchange', f); return () => removeEventListener('hashchange', f) }, [])
  if (!authed) return <Login done={() => setAuthed(true)} />
  const [page = 'overview', arg] = hash.split('/').filter(Boolean)
  const active = page === 'ticket' ? 'tickets' : page
  const found = NAV.find(n => n[0] === active) || NAV[0], Page = page === 'ticket' ? Ticket : found[2]
  return <div className="min-h-screen md:flex"><nav className="flex flex-wrap md:flex-nowrap bg-black text-white md:sticky md:top-0 md:h-screen md:w-56 md:flex-col">
    <p className="hidden p-4 text-lg font-semibold md:block">Support desk</p>
    {NAV.map(([k, n]) => <a key={k} href={'#' + k} aria-current={active === k ? 'page' : undefined} className={`whitespace-nowrap border-b-4 px-4 py-3 md:border-b-0 md:border-l-4 ${active === k ? 'border-orange-500 bg-neutral-900 text-orange-400' : 'border-transparent hover:bg-neutral-900'}`}>{n}</a>)}
    <button className="px-4 py-3 text-left text-neutral-400 hover:text-white cursor-pointer md:mt-auto" onClick={() => { session.token = null; setAuthed(false) }}>Sign out</button></nav>
    <main className="min-w-0 flex-1 bg-white"><header className="flex items-center justify-between gap-3 border-b border-neutral-200 px-6 py-3"><h1 className="text-lg font-semibold">{page === 'ticket' ? 'Ticket' : arg ? label(arg) + ' queue' : found[1]}</h1><Theme /></header>
      <div key={hash} className="enter mx-auto max-w-6xl space-y-4 p-4 md:p-6"><Page id={arg} dept={arg} /></div></main></div>
}
createRoot(document.getElementById('root')).render(<App />)
