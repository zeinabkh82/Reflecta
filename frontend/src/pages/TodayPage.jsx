import { useState } from 'react'
import {
  ArrowLeft,
  BookOpen,
  Feather,
  Lightbulb,
  NotebookPen,
} from 'lucide-react'

const writingPrompts = [
  'کدام لحظهٔ امروز را دوست داری به خاطر بسپاری؟',
  'امروز چه چیزی برخلاف انتظارت پیش رفت؟',
  'چه چیزی امروز را کمی برایت آسان‌تر کرد؟',
  'اگر قرار باشد دربارهٔ یک گفت‌وگوی امروز بنویسی، کدام را انتخاب می‌کنی؟',
]

const fullDate = new Intl.DateTimeFormat('fa-IR', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})

const shortDate = new Intl.DateTimeFormat('fa-IR', {
  day: 'numeric',
  month: 'long',
})

export default function TodayPage({
  draft,
  entries = [],
  onChange,
  onSave,
}) {
  const [promptIndex, setPromptIndex] = useState(-1)

  // در App.jsx یادداشت‌های تازه در ابتدای آرایه ذخیره می‌شوند.
  const recentEntries = entries.slice(0, 3)
  const canSave = draft.trim().length > 0

  function showNextPrompt() {
    setPromptIndex((current) => (current + 1) % writingPrompts.length)
  }

  return (
    <>
      <header className="today-header">
        <div>
          <p className="today-date">{fullDate.format(new Date())}</p>
          <h1>امروز</h1>
        </div>

        <a className="archive-link" href="#journal">
          <BookOpen size={18} aria-hidden="true" />
          <span>دفتر من</span>
          <ArrowLeft size={16} aria-hidden="true" />
        </a>
      </header>

      <div className="today-grid">
        <section className="writing-panel" aria-labelledby="writing-title">
          <div className="panel-title">
            <span className="icon-tile" aria-hidden="true">
              <Feather size={22} />
            </span>

            <h2 id="writing-title">
              <label htmlFor="journal-text">یادداشت امروز</label>
            </h2>
          </div>

          <textarea
            id="journal-text"
            className="writing-area"
            value={draft}
            onChange={(event) => onChange(event.target.value)}
            placeholder="امروز چه چیزی در ذهنت مانده؟"
            rows={8}
          />

          <div aria-live="polite">
            {promptIndex >= 0 && (
              <p className="writing-prompt">
                {writingPrompts[promptIndex]}
              </p>
            )}
          </div>

          <footer className="writing-actions">
            <button
              type="button"
              className="idea-button"
              onClick={showNextPrompt}
            >
              <Lightbulb size={17} aria-hidden="true" />
              <span>
                {promptIndex < 0 ? 'ایده برای نوشتن' : 'یک سؤال دیگر'}
              </span>
            </button>

            <button
              type="button"
              className="save-button"
              disabled={!canSave}
              onClick={onSave}
            >
              <span>ثبت در دفتر</span>
              <ArrowLeft size={17} aria-hidden="true" />
            </button>
          </footer>
        </section>

        <aside className="recent-panel" aria-labelledby="recent-title">
          <div className="panel-title">
            <NotebookPen size={19} aria-hidden="true" />
            <h2 id="recent-title">آخرین نوشته‌ها</h2>
          </div>

          {recentEntries.length === 0 ? (
            <p className="recent-empty">
              اولین یادداشتت را ثبت کن تا اینجا ببینیش.
            </p>
          ) : (
            recentEntries.map((entry) => (
              <details className="recent-entry" key={entry.id}>
                <summary>
                  <time dateTime={entry.createdAt}>
                    {shortDate.format(new Date(entry.createdAt))}
                  </time>
                  <span>{entry.text.trim().split('\n')[0]}</span>
                </summary>

                <p>{entry.text}</p>
              </details>
            ))
          )}
        </aside>
      </div>
    </>
  )
}