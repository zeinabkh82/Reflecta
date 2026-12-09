const TOKEN_KEY = 'reflecta.auth.token'

export function getToken() {
    return sessionStorage.getItem(TOKEN_KEY)
}

export async function login(username, password) {
    const response = await fetch('/api/v1/auth/login/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
    })

    if (response.status === 400 || response.status === 401) {
        throw new Error('نام کاربری یا رمز عبور اشتباه است.')
    }
    if (response.status === 429) {
        throw new Error('تعداد تلاش‌ها زیاد است. کمی صبر کن و دوباره وارد شو.')
    }
    if (!response.ok) {
        throw new Error(`ورود انجام نشد (کد ${response.status}).`)
    }

    const data = await response.json()
    if (typeof data.token !== 'string' || !data.token) {
        throw new Error('توکن ورود از سرور دریافت نشد.')
    }

    sessionStorage.setItem(TOKEN_KEY, data.token)
}

export async function getCurrentUser() {
    const token = getToken()
    if (!token) return null

    const response = await fetch('/api/v1/auth/me/', {
        headers: { Authorization: `Token ${token}` },
    })

    if (response.status === 401) {
        sessionStorage.removeItem(TOKEN_KEY)
        return null
    }
    if (!response.ok) throw new Error('اطلاعات حساب دریافت نشد.')

    return response.json()
}

export async function logout() {
    const token = getToken()
    if (!token) return

    const response = await fetch('/api/v1/auth/logout/', {
        method: 'POST',
        headers: { Authorization: `Token ${token}` },
    })

    if (!response.ok && response.status !== 401) {
        throw new Error('خروج کامل نشد. دوباره تلاش کن.')
    }

    sessionStorage.removeItem(TOKEN_KEY)
}