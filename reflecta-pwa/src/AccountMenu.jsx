import { useEffect, useState } from 'react'
import { getCurrentUser, getToken, logout } from './auth.js'

export default function AccountMenu() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(getToken()))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    getCurrentUser()
      .then((account) => {
        if (active) setUser(account)
      })
      .catch(() => {
        if (active) setError('اطلاعات حساب دریافت نشد. صفحه را رفرش کن.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => { active = false }
  }, [])

  async function handleLogout() {
    setBusy(true)
    setError('')

    try {
      await logout()
      setUser(null)
    } catch {
      setError('خروج کامل نشد. اتصال را بررسی کن و دوباره بزن.')
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <span role="status">در حال بررسی حساب…</span>

  return (
    <nav aria-label="حساب کاربری" dir="rtl">
      {user ? (
        <>
          <span>حساب: <bdi>{user.username}</bdi></span>
          {' · '}
          <button type="button" disabled={busy} onClick={handleLogout}>
            {busy ? 'در حال خروج…' : 'خروج'}
          </button>
        </>
      ) : (
        <>
          <a href="/login">ورود</a>
          {' · '}
          <a href="/register">ساخت حساب</a>
        </>
      )}

      {error && <span role="alert"> {error}</span>}
    </nav>
  )
}