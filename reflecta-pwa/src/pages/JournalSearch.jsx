import { useId, useState } from 'react'
import { getToken } from '../auth.js'

const date = new Intl.DateTimeFormat('fa-IR', { dateStyle: 'medium' })

async function journalRequest(path, options = {}) {
  const response = await fetch('/api/v1/journals/' + path, {
    ...options,
    headers: { ...options.headers, Authorization: 'Token ' + getToken() },
  })
  if (response.status === 401) throw new Error('نشست شما منقضی شده. دوباره وارد شوید.')
  if (response.status === 404) throw new Error('این یادداشت دیگر در دسترس نیست.')
  if (!response.ok) throw new Error('درخواست انجام نشد. دوباره تلاش کنید.')
  return response.json()
}

function JournalSearchResult({ result }) {
  const textId = useId()
  const [entry, setEntry] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function openEntry() {
    if (entry) {
      setEntry(null)
      return
    }
    setLoading(true)
    setError('')
    try {
      setEntry(await journalRequest(result.source.entry_id + '/'))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return <article className="entry">
    <time dateTime={result.source.date}>{date.format(new Date(result.source.date))}</time>
    <p id={textId} dir="auto">{entry ? entry.text : result.text}</p>
    {result.has_more !== false && (
      <button type="button" className="quiet" disabled={loading} onClick={openEntry}
        aria-expanded={Boolean(entry)} aria-controls={textId}>
        {loading ? 'در حال دریافت…' : entry ? 'نمایش بخش مرتبط' : 'دیدن کل یادداشت'}
      </button>
    )}
    {error && <p role="alert">{error}</p>}
  </article>
}

export default function JournalSearch() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    if (!query.trim() || loading) return
    setLoading(true)
    setResults(null)
    setError('')
    try {
      const data = await journalRequest('search/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: query.trim() }),
      })
      setResults(data.results)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return <section className="journal-search" aria-labelledby="journal-search-title">
    <h2 id="journal-search-title">جست‌وجو در یادداشت‌ها</h2>
    <form onSubmit={submit}>
      <label htmlFor="journal-search-query">دنبال چه موضوعی می‌گردی؟</label>
      <div className="journal-search-controls">
        <input id="journal-search-query" type="search" value={query}
          placeholder="مثلاً کی فشار کاری داشتم؟" maxLength={500}
          onChange={event => setQuery(event.target.value)} required />
        <button className="solid" disabled={loading || !query.trim()}>جست‌وجو</button>
      </div>
    </form>
    {loading && <p role="status">در حال جست‌وجو…</p>}
    {error && <p role="alert">{error}</p>}
    {results?.length === 0 && <p role="status">یادداشتی برای نمایش پیدا نشد.</p>}
    {results?.map(result => <JournalSearchResult key={result.id} result={result} />)}
  </section>
}
