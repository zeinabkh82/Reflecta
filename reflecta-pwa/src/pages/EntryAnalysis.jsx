import './entry-analysis.css'

const labels = {
  joy: 'شادی',
  sadness: 'اندوه',
  worry: 'نگرانی',
  anger: 'خشم',
}

export default function EntryAnalysis({ analysis }) {
  return (
    <section className="entry-analysis" aria-label="نشانه‌های احساسی در متن">
      <h3>نشانه‌های احساسی در متن</h3>
      {!analysis ? <p>نتیجهٔ تحلیل از سرور دریافت نشد.</p> :
        analysis.emotions.length === 0 ? (
          <p>{analysis.status === 'empty' ? 'این یادداشت متنی ندارد.' : 'در این نوشته عبارت شناخته‌شده‌ای پیدا نشد.'}</p>
        ) : (
          <ul>{analysis.emotions.map(({ label, evidence }) => {
            const phrases = [...new Set(evidence.map(item => item.text))]
            return (
              <li key={label}>
                <span className={'cue-tag cue-' + label}>{labels[label] ?? label}</span>
                <span>{phrases.map(text => '«' + text + '»').join('، ')}</span>
              </li>
            )
          })}</ul>
        )}
    </section>
  )
}
