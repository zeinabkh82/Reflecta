import { useState } from 'react'
import { login } from '../auth.js'
import './RegisterPage.css'

export default function LoginPage() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    if (busy) return

    const data = new FormData(event.currentTarget)
    setBusy(true)
    setError('')

    try {
      await login(data.get('username').trim(), data.get('password'))
      window.location.replace('/')
    } catch (err) {
      setError(
        err instanceof TypeError
          ? 'ارتباط با سرور برقرار نشد. بررسی کن که Django اجرا باشد.'
          : err.message
      )
      setBusy(false)
    }
  }

  return (
    <main className="register-page" dir="rtl">
      <section className="register-card" aria-labelledby="login-title">
        <a className="register-back" href="/">بازگشت به یادداشت امروز</a>
        <h1 id="login-title">ورود به حساب</h1>

        <form onSubmit={handleSubmit}>
          <label htmlFor="login-username">نام کاربری</label>
          <input
            id="login-username"
            name="username"
            autoComplete="username"
            dir="auto"
            required
          />

          <label htmlFor="login-password">رمز عبور</label>
          <input
            id="login-password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
          />

          {error && <p role="alert">{error}</p>}

          <button type="submit" disabled={busy}>
            {busy ? 'در حال ورود…' : 'ورود'}
          </button>
        </form>

        <p>هنوز حساب نداری؟ <a href="/register">ساخت حساب</a></p>
      </section>
    </main>
  )
}