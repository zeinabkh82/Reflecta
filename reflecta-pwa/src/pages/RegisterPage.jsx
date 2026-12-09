import { useState } from 'react'
import './RegisterPage.css'

export default function RegisterPage() {
  const [errors, setErrors] = useState({})
  const [busy, setBusy] = useState(false)
  const [createdUser, setCreatedUser] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    if (busy) return

    const form = event.currentTarget
    const data = new FormData(form)
    const username = data.get('username').trim()
    const password = data.get('password')
    const confirmPassword = data.get('confirmPassword')

    const nextErrors = {}
    if (!username) nextErrors.username = 'نام کاربری را وارد کن.'
    if (password !== confirmPassword) {
      nextErrors.confirmPassword = 'دو رمز واردشده با هم فرق دارند.'
    }

    setErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    setBusy(true)
    try {
      const response = await fetch('/api/v1/auth/register/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      })

      if (response.status === 201) {
        form.reset()
        setCreatedUser(username)
        return
      }

      if (response.status === 400) {
        const details = await response.json()
        setErrors({
          username: details.username?.join(' '),
          password: details.password?.join(' '),
          general: details.non_field_errors?.join(' '),
        })
      } else if (response.status === 429) {
        setErrors({ general: 'تعداد تلاش‌ها زیاد است. کمی صبر کن و دوباره امتحان کن.' })
      } else {
        setErrors({ general: `ثبت‌نام انجام نشد (کد ${response.status}). اجرای بک‌اند را بررسی کن.` })
      }
    } catch {
      setErrors({ general: 'پاسخ بک‌اند دریافت نشد. بررسی کن که Django روی پورت 8000 اجرا باشد.' })
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="register-page" dir="rtl">
      <section className="register-card" aria-labelledby="register-title">
        <a className="register-back" href="/">بازگشت به یادداشت امروز</a>
        <h1 id="register-title">ساخت حساب</h1>

        {createdUser ? (
          <p role="status">
            حساب <strong dir="auto">{createdUser}</strong> ساخته شد.
            {' '}<a href="/login">ورود به حساب</a>
          </p>
        ) : (
          <form onSubmit={handleSubmit}>
            <label htmlFor="username">نام کاربری</label>
            <input id="username" name="username" autoComplete="username"
              dir="auto" maxLength={150} required
              aria-invalid={Boolean(errors.username)}
              aria-describedby={errors.username ? 'username-error' : undefined} />
            {errors.username && <small id="username-error" role="alert">{errors.username}</small>}

            <label htmlFor="password">رمز عبور</label>
            <input id="password" name="password" type="password"
              autoComplete="new-password" minLength={8} maxLength={128} required
              aria-invalid={Boolean(errors.password)}
              aria-describedby={errors.password ? 'password-error' : undefined} />
            {errors.password && <small id="password-error" role="alert">{errors.password}</small>}

            <label htmlFor="confirmPassword">تکرار رمز عبور</label>
            <input id="confirmPassword" name="confirmPassword" type="password"
              autoComplete="new-password" required
              aria-invalid={Boolean(errors.confirmPassword)}
              aria-describedby={errors.confirmPassword ? 'confirm-error' : undefined} />
            {errors.confirmPassword && <small id="confirm-error" role="alert">{errors.confirmPassword}</small>}

            {errors.general && <p role="alert">{errors.general}</p>}
            <button type="submit" disabled={busy}>
              {busy ? 'در حال ساخت حساب…' : 'ساخت حساب'}
            </button>
          </form>
        )}
      </section>
    </main>
  )
}