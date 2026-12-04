const ENTRIES_KEY = 'reflecta.entries.v1'
const DRAFT_KEY = 'reflecta.today.draft'

export function readEntries() {
    const raw = localStorage.getItem(ENTRIES_KEY)
    if (!raw) return []

    const entries = JSON.parse(raw)

    if (!Array.isArray(entries)) {
        throw new Error('ساختار دفتر قابل خواندن نیست.')
    }

    return entries
}

export function createEntry(text) {
    const entry = {
        id: crypto.randomUUID(),
        text: text.trim(),
        createdAt: new Date().toISOString(),
    }

    const next = [entry, ...readEntries()]
    localStorage.setItem(ENTRIES_KEY, JSON.stringify(next))
    return next
}

export function readDraft() {
    const draft = localStorage.getItem(DRAFT_KEY)
    if (draft === null) return ''

    return draft
}

export function writeDraft(text) {
    if (text) {
        localStorage.setItem(DRAFT_KEY, text)
    } else {
        localStorage.removeItem(DRAFT_KEY)
    }
}