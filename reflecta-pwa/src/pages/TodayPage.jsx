import { getToken } from '../auth.js'
import VoiceRecorder from '../features/voice/VoiceRecorder.jsx'
import { transcribeAudio } from '../features/voice/transcribeAudio.js'
import { useEffect, useState } from 'react'
import { readDraft, saveDraft } from '../features/journal/draftStorage.js'


const dateFormatter = new Intl.DateTimeFormat('fa-IR', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})

export default function TodayPage({ user }) {
  const draftKey = user ? 'reflecta.draft.user.' + user.id : 'reflecta.guest.compose-draft.v1'
  const [saving, setSaving] = useState(false)
  const [feedback, setFeedback] = useState('')
const [text, setText] = useState(() => readDraft(draftKey))
const [draftError, setDraftError] = useState(false)

useEffect(() => {
  const saved = saveDraft(text, draftKey)
  setDraftError(!saved)
}, [text, draftKey])
  const characterCount = Array.from(text).length.toLocaleString('fa-IR')
  const [isTranscribing, setIsTranscribing] = useState(false)
const [voiceMessage, setVoiceMessage] = useState('')
const [isRecording, setIsRecording] = useState(false)

async function submitAudio(file) {
  if (!file || isTranscribing) return

  setIsTranscribing(true)
  setVoiceMessage('در حال تبدیل صدا به متن فارسی…')

  try {
    const transcript = await transcribeAudio(file)

    setText((currentText) =>
      currentText ? `${currentText}\n${transcript}` : transcript
    )

    setVoiceMessage('متن صدا به یادداشت اضافه شد. می‌توانی آن را ویرایش کنی.')
  } catch (error) {
    setVoiceMessage(error.message)
  } finally {
    setIsTranscribing(false)
  }
}

function handleAudioFile(event) {
  const file = event.target.files?.[0]
  event.target.value = ''

  if (file) submitAudio(file)
}
  async function saveEntry() {
    if (saving || !text.trim()) return
    setSaving(true)
    setFeedback('')
    try {
      const response = await fetch('/api/v1/journals/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Token ' + getToken() },
        body: JSON.stringify({ text }),
      })
      if (response.status === 401) throw new Error('ورود منقضی شده است. دوباره وارد شو.')
      if (!response.ok) throw new Error('ذخیره انجام نشد. دوباره تلاش کن.')
      setText('')
      setFeedback('یادداشت در حساب ذخیره شد.')
    } catch (err) {
      setFeedback(err instanceof TypeError ? 'ارتباط با سرور برقرار نشد.' : err.message)
    } finally {
      setSaving(false)
    }
  }
  return (
    <main className="today-page">
      <p className="desk-date">{dateFormatter.format(new Date())}</p>

      <h1 className="page-title">یادداشت امروز</h1>

      <section className="editor-card" aria-labelledby="editor-title">
        <h2 id="editor-title">
          <label htmlFor="journal-text">چه چیزی در ذهنت می‌گذرد؟</label>
        </h2>

        <textarea
          id="journal-text"
          className="journal-input"
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="امروز وقتی که…"
          rows={8}
          disabled={saving}
        />
        

<div className="voice-tools">
  <VoiceRecorder
    disabled={saving || isTranscribing}
    onFileReady={submitAudio}
    onRecordingChange={setIsRecording}
    onMessage={setVoiceMessage}
  />

  <label className="audio-picker">
    <span>انتخاب فایل صوتی</span>
    <input
      type="file"
      accept=".webm,.mp4,.m4a,.mp3,.wav,.ogg"
      disabled={saving || isTranscribing || isRecording}
      onChange={handleAudioFile}
    />
  </label>

  <p className="voice-message" role="status">
    {voiceMessage}
  </p>
</div>
        <footer className="editor-footer">
          <span>
  {draftError
    ? 'ذخیرهٔ پیش‌نویس ممکن نشد؛ پیش از خروج متنت را کپی کن.'
    : 'پیش‌نویس همین تب'}
</span>
          <span>{characterCount} نویسه</span>
        </footer>
        <div className="save-row">
          {user ? <button className="solid" disabled={saving || isRecording || isTranscribing || !text.trim() || Array.from(text).length > 20000} onClick={saveEntry}>
            {saving ? 'در حال ذخیره…' : 'ذخیره در حساب'}
          </button> : <a className="solid" href="/login">ورود برای ذخیره در حساب</a>}
          <span role="status">{Array.from(text).length > 20000 ? 'حداکثر ۲۰٬۰۰۰ نویسه مجاز است.' : feedback}</span>
        </div>
      </section>
    </main>
  )
}
