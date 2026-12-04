import { useEffect, useState } from 'react'
import AuthPage from './pages/AuthPage.jsx'
import AppShell from './components/AppShell.jsx'
import TodayPage from './pages/TodayPage.jsx'
import JournalPage from './pages/JournalPage.jsx'
import {
  createEntry,
  readDraft,
  readEntries,
  writeDraft,
} from './features/journal/storage.js'

import './App.css'

function getCurrentPage() {
  const route = window.location.hash.slice(1)
  const pages = ['today', 'journal', 'login', 'register']

  return pages.includes(route) ? route : 'today'
}

function loadJournal() {
  try {
    return {
      entries: readEntries(),
      draft: readDraft(),
      message: '',
    }
  } catch {
    return {
      entries: [],
      draft: '',
      message: 'خواندن اطلاعات ذخیره‌شده در این مرورگر ممکن نشد.',
    }
  }
}

export default function App() {
  const [initial] = useState(loadJournal)
  const [page, setPage] = useState(getCurrentPage)
  const [entries, setEntries] = useState(initial.entries)
  const [draft, setDraft] = useState(initial.draft)
  const [message, setMessage] = useState(initial.message)

  useEffect(() => {
    function handleHashChange() {
      setPage(getCurrentPage())
    }

    window.addEventListener('hashchange', handleHashChange)

    return () => {
      window.removeEventListener('hashchange', handleHashChange)
    }
  }, [])

useEffect(() => {
  const titles = {
    today: 'امروز',
    journal: 'دفتر من',
    login: 'ورود',
    register: 'ثبت‌نام',
  }

  document.title = `${titles[page]} | Reflecta`
}, [page])
  function changeDraft(text) {
    setDraft(text)

    try {
      writeDraft(text)
      setMessage('')
    } catch {
      setMessage('ذخیرهٔ پیش‌نویس ممکن نشد. پیش از خروج، متن را کپی کن.')
    }
  }

  function saveEntry() {
    const text = draft.trim()
    if (!text) return

    try {
      const updatedEntries = createEntry(text)
      setEntries(updatedEntries)
    } catch {
      setMessage('یادداشت ذخیره نشد. متنت هنوز در ویرایشگر باقی مانده است.')
      return
    }

    setDraft('')

    try {
      writeDraft('')
      setMessage('یادداشتت در دفتر این مرورگر ذخیره شد.')
    } catch {
      setMessage('یادداشت ثبت شد، اما پاک‌کردن پیش‌نویس قبلی ممکن نشد.')
    }

    window.location.hash = 'journal'
  }
if (page === 'login' || page === 'register') {
  return <AuthPage key={page} mode={page} />
}
  return (
    <AppShell page={page}>
      {page === 'today' ? (
        <TodayPage
          draft={draft}
          entries={entries}
          onChange={changeDraft}
          onSave={saveEntry}
        />
      ) : (
        <JournalPage entries={entries} />
      )}

      <p className="status-message" role="status">
        {message}
      </p>
    </AppShell>
  )
}