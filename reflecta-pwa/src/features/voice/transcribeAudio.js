const MAX_FILE_SIZE = 20 * 1024 * 1024
const ALLOWED_EXTENSIONS = /\.(webm|mp4|m4a|mp3|wav|ogg)$/i

export async function transcribeAudio(file) {
    if (!file.size) {
        throw new Error('فایل صوتی خالی است.')
    }

    if (!ALLOWED_EXTENSIONS.test(file.name)) {
        throw new Error('فایل باید از نوع m4a، mp3، wav، webm، mp4 یا ogg باشد.')
    }

    if (file.size > MAX_FILE_SIZE) {
        throw new Error('حجم فایل باید حداکثر ۲۰ مگابایت باشد.')
    }

    const body = new FormData()
    body.append('file', file)

    let response
    try {
        response = await fetch('/api/stt/transcribe', {
            method: 'POST',
            body,
        })
    } catch {
        throw new Error('ارتباط با برنامه قطع شد. اتصال را بررسی کن.')
    }

    if (!response.ok) {
        throw new Error(
            `تبدیل صدا انجام نشد (کد ${response.status}). ترمینال سرویس صوتی را بررسی کن.`
        )
    }

    const data = await response.json()

    if (typeof data.text !== 'string' || !data.text.trim()) {
        throw new Error('سرویس صوتی متن قابل‌خواندنی برنگرداند.')
    }

    return data.text.trim()
}