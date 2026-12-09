const DRAFT_KEY = 'reflecta.guest.compose-draft.v1'

export function readDraft(key = DRAFT_KEY) {
    try {
        const draft = sessionStorage.getItem(key)
        return draft || ''
    } catch {
        return ''
    }
}

export function saveDraft(text, key = DRAFT_KEY) {
    try {
        if (text === '') {
            sessionStorage.removeItem(key)
        } else {
            sessionStorage.setItem(key, text)
        }

        return true
    } catch {
        return false
    }
}
