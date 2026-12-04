import reflectaLogo from '../assets/brand/reflecta-logo.png'
const destinations = [
  { id: 'today', label: 'امروز' },
  { id: 'journal', label: 'دفتر من' },
]

export default function AppShell({ page, children }) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
       <a className="brand" href="#today" aria-label="رفلکتا، صفحهٔ امروز">
  <img
    className="brand-logo"
    src={reflectaLogo}
    alt="Reflecta"
  />
</a>

        <nav className="navigation" aria-label="منوی اصلی">
          {destinations.map(({ id, label }) => (
            <a
              key={id}
              href={`#${id}`}
              aria-current={page === id ? 'page' : undefined}
            >
              {label}
            </a>
          ))}
          <a href="#login">ورود به حساب</a>
        </nav>
      </aside>

      <main className="workspace">{children}</main>
    </div>
  )
}