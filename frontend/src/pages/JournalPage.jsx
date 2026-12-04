import { useState } from 'react'

const dateFormatter = new Intl.DateTimeFormat('fa-IR', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})

function normalizeText(text) {
  return text.replaceAll('ي', 'ی').replaceAll('ك', 'ک').trim()
}

export default function JournalPage({ entries = [] }) {
  const [query, setQuery] = useState('')
  const search = normalizeText(query)

  const visibleEntries = entries.filter((entry) =>
    normalizeText(entry.text).includes(search)
  )

  return (
    <>
      <header className="page-heading">
        <p className="eyebrow">
          {entries.length.toLocaleString('fa-IR')} یادداشت
        </p>
        <h1>دفتر من</h1>
      </header>

      <label className="search-label" htmlFor="journal-search">
        جست‌وجو در نوشته‌ها
      </label>

      <input
        id="journal-search"
        className="search-input"
        type="search"
        placeholder="یک واژه از یادداشتت را بنویس…"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />

      <div className="entry-list">
        {visibleEntries.map((entry) => (
          <details className="entry-card" key={entry.id}>
            <summary>
              <time dateTime={entry.createdAt}>
                {dateFormatter.format(new Date(entry.createdAt))}
              </time>
              <span className="entry-preview">
                {entry.text.trim().split('\n')[0]}
              </span>
            </summary>
            <p className="entry-body">{entry.text}</p>
          </details>
        ))}

        {entries.length === 0 && (
          <section className="empty-state">
            <h2>دفترت هنوز خالی است</h2>
            <a href="#today">اولین یادداشتم را بنویسم</a>
          </section>
        )}

        {entries.length > 0 && visibleEntries.length === 0 && (
          <section className="empty-state">
            <h2>یادداشتی با این عبارت پیدا نشد</h2>
            <button
              type="button"
              className="text-button"
              onClick={() => setQuery('')}
            >
              پاک‌کردن جست‌وجو
            </button>
          </section>
        )}
      </div>
    </>
  )
}