import { useState } from 'react'
import reflectaLogo from '../assets/brand/reflecta-logo.png'
import '../styles/auth.css'

export default function AuthPage({ mode }) {
  const isRegister = mode === 'register'
  const [showPassword, setShowPassword] = useState(false)
  const [message, setMessage] = useState('')

  function handleSubmit(event) {
    event.preventDefault()
    setMessage(
      isRegister
        ? 'این فرم فعلاً پیش‌نمایش است. هنوز حسابی ساخته نشده است.'
        : 'این فرم فعلاً پیش‌نمایش است. ورود پس از اتصال سرویس حساب کاربری فعال می‌شود.'
    )
  }

  return (
    <main className="auth-page" dir="rtl">
      <section className="auth-card" aria-labelledby="auth-title">
        <img className="auth-logo" src={reflectaLogo} alt="Reflecta" />

        <header className="auth-heading">
          <h1 id="auth-title">
            {isRegister ? 'حساب رفلکتا بساز' : 'ورود به رفلکتا'}
          </h1>
          <p>
            {isRegister
              ? 'برای شروع دفتر شخصی‌ات، ایمیل و رمز عبورت را انتخاب کن.'
              : 'با ایمیلی که هنگام ثبت‌نام استفاده کردی وارد شو.'}
          </p>
        </header>

        <form className="auth-form" onSubmit={handleSubmit}>
          <div className="auth-field">
            <label htmlFor="auth-email">ایمیل</label>
            <input
              id="auth-email"
              name="email"
              type="email"
              dir="ltr"
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              placeholder="name@example.com"
              required
            />
          </div>

          <div className="auth-field">
            <label htmlFor="auth-password">رمز عبور</label>

            <div className="auth-password">
              <input
                id="auth-password"
                name="password"
                type={showPassword ? 'text' : 'password'}
                dir="ltr"
                autoComplete={isRegister ? 'new-password' : 'current-password'}
                required
              />
              <button
                type="button"
                className="auth-reveal"
                aria-controls="auth-password"
                aria-label={showPassword ? 'پنهان کردن رمز عبور' : 'نمایش رمز عبور'}
                onClick={() => setShowPassword((value) => !value)}
              >
                {showPassword ? 'پنهان' : 'نمایش'}
              </button>
            </div>
          </div>

          <button type="submit" className="auth-submit">
            {isRegister ? 'ساخت حساب' : 'ورود'}
          </button>

          <p className="auth-status" role="status">{message}</p>
        </form>

        <p className="auth-switch">
          {isRegister ? 'قبلاً حساب ساخته‌ای؟' : 'هنوز حساب نداری؟'}{' '}
          <a href={isRegister ? '#login' : '#register'}>
            {isRegister ? 'وارد شو' : 'ثبت‌نام کن'}
          </a>
        </p>
      </section>
    </main>
  )
}