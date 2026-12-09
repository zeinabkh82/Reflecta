import { useEffect, useRef, useState } from 'react'

const formats = [
  { mimeType: 'audio/webm', extension: 'webm' },
  { mimeType: 'audio/mp4', extension: 'mp4' },
  { mimeType: 'audio/ogg', extension: 'ogg' },
]

export default function VoiceRecorder({
  disabled,
  onFileReady,
  onRecordingChange,
  onMessage,
}) {
  const [phase, setPhase] = useState('idle')
  const recorderRef = useRef(null)
  const mountedRef = useRef(false)

  useEffect(() => {
    mountedRef.current = true

    return () => {
      mountedRef.current = false

      const recorder = recorderRef.current
      if (!recorder) return

      // اگر کاربر از صفحه خارج شد، میکروفون آزاد شود.
      recorder.onstop = null
      recorder.onerror = null

      if (recorder.state === 'recording') {
        recorder.stop()
      }

      recorder.stream.getTracks().forEach((track) => track.stop())
    }
  }, [])

  async function startRecording() {
    if (disabled || phase !== 'idle') return

    const format = formats.find(({ mimeType }) =>
      window.MediaRecorder?.isTypeSupported(mimeType)
    )

    if (!format || !navigator.mediaDevices?.getUserMedia) {
      onMessage('ضبط میکروفون در این صفحه در دسترس نیست. می‌توانی فایل صوتی انتخاب کنی.')
      return
    }

    setPhase('asking')
    onRecordingChange(true)
    onMessage('برای شروع ضبط، اجازهٔ استفاده از میکروفون را بده.')

    let stream

    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true })

      if (!mountedRef.current) {
        stream.getTracks().forEach((track) => track.stop())
        return
      }

      const recorder = new MediaRecorder(stream, {
        mimeType: format.mimeType,
      })

      recorderRef.current = recorder
      const chunks = []

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunks.push(event.data)
      }

      function releaseMicrophone() {
        stream.getTracks().forEach((track) => track.stop())
        recorderRef.current = null
        setPhase('idle')
        onRecordingChange(false)
      }

      recorder.onerror = () => {
        recorder.onstop = null
        releaseMicrophone()
        onMessage('ضبط قطع شد. میکروفون را بررسی کن و دوباره امتحان کن.')
      }

      recorder.onstop = () => {
        releaseMicrophone()

        const file = new File(chunks, `recording.${format.extension}`, {
          type: recorder.mimeType,
        })

        if (!file.size) {
          onMessage('صدایی ثبت نشد. چند ثانیه صحبت کن و دوباره امتحان کن.')
          return
        }

        onFileReady(file)
      }

      recorder.start()
      setPhase('recording')
      onMessage('ضبط شروع شد. بعد از صحبت، «پایان ضبط و ارسال» را بزن.')
    } catch (error) {
      stream?.getTracks().forEach((track) => track.stop())
      recorderRef.current = null

      if (!mountedRef.current) return

      setPhase('idle')
      onRecordingChange(false)
      onMessage(
        error.name === 'NotAllowedError'
          ? 'اجازهٔ میکروفون داده نشد. از تنظیمات کنار آدرس مرورگر، دسترسی را فعال کن.'
          : 'میکروفون باز نشد. اتصال میکروفون و تنظیمات ورودی صدا را بررسی کن.'
      )
    }
  }

  function stopRecording() {
    const recorder = recorderRef.current

    if (recorder?.state === 'recording') {
      setPhase('stopping')
      recorder.stop()
    }
  }

  const recording = phase === 'recording'

  return (
    <button
      type="button"
      className={`record-button${recording ? ' is-recording' : ''}`}
      disabled={disabled || phase === 'asking' || phase === 'stopping'}
      onClick={recording ? stopRecording : startRecording}
    >
      <span aria-hidden="true">{recording ? '■' : '●'}</span>
      {recording ? 'پایان ضبط و ارسال' : 'ضبط صدا'}
    </button>
  )
}