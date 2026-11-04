import { NavLink, Outlet } from 'react-router'
import { FilePlus, Folder, House, Mail, MessageCircle } from 'lucide-react'

const NAV_ITEMS = [
  { to: '/', label: 'Start', icon: House },
  { to: '/letters/new', label: 'Brief', icon: FilePlus },
  { to: '/cases', label: 'Vorgänge', icon: Folder },
  { to: '/chat', label: 'Chat', icon: MessageCircle },
]

/** Shared frame of every screen: header, current page and bottom navigation. */
export default function Layout() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <Mail size={18} aria-hidden="true" />
        <span>Postfach Pilot</span>
      </header>

      <main className="app-main">
        <Outlet />
      </main>

      <nav className="bottom-nav" aria-label="Hauptnavigation">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} end={to === '/'} className="nav-item">
            <Icon size={20} aria-hidden="true" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  )
}