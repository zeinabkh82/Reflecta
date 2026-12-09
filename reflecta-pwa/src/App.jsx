import { useEffect, useState } from 'react'
import { getCurrentUser, getToken, logout } from './auth.js'
import TodayPage from './pages/TodayPage.jsx'
import Dashboard from './pages/Dashboard.jsx'
import LoginPage from './pages/LoginPage.jsx'
import RegisterPage from './pages/RegisterPage.jsx'
import './workspace.css'

export default function App() {
  const path = location.pathname.replace(/\/$/, '') || '/'
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(getToken()))
  const [error, setError] = useState('')
  const [leaving, setLeaving] = useState(false)

  useEffect(() => {
    let active = true
    getCurrentUser().then(account => { if (active) setUser(account) })
      .catch(() => { if (active) setError('حساب بارگذاری نشد. اتصال بک‌اند را بررسی کن.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  async function signOut() {
    setLeaving(true)
    try {
      await logout()
      location.replace('/')
    } catch {
      setError('خروج انجام نشد. دوباره تلاش کن.')
      setLeaving(false)
    }
  }

  const links = [['/', 'امروز'], ...(user ? [['/dashboard', 'داشبورد من']] : [])]
  let page
  if (path === '/login') page = <LoginPage />
  else if (path === '/register') page = <RegisterPage />
  else if (loading) page = <p className="notice" role="status">در حال بارگذاری حساب…</p>
  else if (error && !user) page = null
  else if (path === '/dashboard') page = user ? <Dashboard user={user} /> :
    <section className="notice"><h1>داشبورد من</h1><a href="/login">برای دیدن یادداشت‌ها وارد شو</a></section>
  else if (path === '/') page = <TodayPage key={user?.id ?? 'guest'} user={user} />
  else page = <section className="notice"><h1>صفحه پیدا نشد</h1><a href="/">بازگشت به امروز</a></section>

  return <div dir="rtl" className="reflecta">
    <header className="topbar"><div className="bar-inner">
      <a className="wordmark" href="/" lang="en" dir="ltr">Reflecta<span>.</span></a>
      <nav className="destinations" aria-label="صفحه‌ها">{links.map(([href, label]) =>
        <a key={href} href={href} aria-current={path === href ? 'page' : undefined}>{label}</a>
      )}</nav>
      <div className="account-actions">
        {loading ? <span>…</span> : user ? <>
          <bdi className="username">{user.username}</bdi>
          <button className="quiet" disabled={leaving} onClick={signOut}>خروج</button>
        </> : <>
          <a className="quiet" href="/login" aria-current={path === '/login' ? 'page' : undefined}>ورود</a>
          <a className="solid" href="/register" aria-current={path === '/register' ? 'page' : undefined}>ساخت حساب</a>
        </>}
      </div>
    </div></header>
    {error && <div className="notice" role="alert">{error} <button className="quiet" onClick={() => location.reload()}>تلاش مجدد</button></div>}
    {page}
  </div>
}
