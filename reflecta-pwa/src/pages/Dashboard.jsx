import { useEffect, useState } from 'react'
import EntryAnalysis from './EntryAnalysis.jsx'
import JournalSearch from './JournalSearch.jsx'
import { getToken } from '../auth.js'

const number = new Intl.NumberFormat('fa-IR')
const date = new Intl.DateTimeFormat('fa-IR', { day: 'numeric', month: 'long', year: 'numeric' })

export default function Dashboard({ user }) {
  const [page, setPage] = useState(1)
  const [retry, setRetry] = useState(0)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setError('')
      setData(null)
      try {
        const response = await fetch('/api/v1/journals/?page=' + page, {
          headers: { Authorization: 'Token ' + getToken() },
          signal: controller.signal,
        })
        if (!response.ok) throw new Error(response.status === 401 ? 'ورود منقضی شده است.' : 'فهرست یادداشت‌ها دریافت نشد.')
        const result = await response.json()
        if (!controller.signal.aborted) setData(result)
      } catch (err) {
        if (!controller.signal.aborted) setError(err instanceof TypeError ? 'ارتباط با سرور برقرار نشد.' : err.message)
      }
    }
    load()
    return () => controller.abort()
  }, [page, retry])

  return <main className="desk">
    <div className="desk-date">{date.format(new Date())}</div>
    <div className="desk-heading"><div><h1>داشبورد من</h1><p>سلام، <bdi>{user.username}</bdi></p></div>
      <a className="solid" href="/">＋ نوشتن یادداشت</a>
    </div>
    <div className="ledger">
      <aside className="book"><span className="book-rule" aria-hidden="true" />
        <h2>دفتر شخصی</h2>
        <div className="book-stat"><strong>{data ? number.format(data.count) : '—'}</strong><span>یادداشت ثبت‌شده</span></div>
      </aside>
      <section className="entries" aria-labelledby="archive-title">
        <JournalSearch />
        <h2 id="archive-title">یادداشت‌های من</h2>
        {error ? <div role="alert">{error} <button className="quiet" onClick={() => setRetry(retry + 1)}>تلاش مجدد</button> <a href="/login">ورود</a></div> :
          !data ? <p role="status">در حال دریافت یادداشت‌ها…</p> :
          data.count === 0 ? <div className="empty"><h3>اولین صفحهٔ دفترت را بنویس</h3><p>بعد از «ذخیره در حساب»، نوشته‌ات اینجا ظاهر می‌شود.</p><a href="/">رفتن به یادداشت امروز ←</a></div> :
          <>
            {data.results.map(entry => <details className="entry" key={entry.id}>
              <summary><time dateTime={entry.created_at}>{date.format(new Date(entry.created_at))}</time>
                <span dir="auto">{entry.text}</span></summary>
              <p dir="auto">{entry.text}</p>
              <EntryAnalysis analysis={entry.analysis} />
            </details>)}
            {(data.previous || data.next) && <nav className="pager" aria-label="صفحات یادداشت‌ها">
              <button className="quiet" disabled={!data.previous} onClick={() => setPage(page - 1)}>قبلی</button>
              <span>صفحهٔ {number.format(page)}</span>
              <button className="quiet" disabled={!data.next} onClick={() => setPage(page + 1)}>بعدی</button>
            </nav>}
          </>}
      </section>
    </div>
  </main>
}
