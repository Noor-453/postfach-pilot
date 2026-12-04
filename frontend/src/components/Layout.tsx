import { NavLink, Outlet } from 'react-router'
import { FilePlus, Folder, House, LogOut, Mail, MessageCircle } from 'lucide-react'
import { useAuth } from '../auth/context'

const NAV_ITEMS = [
  { to: '/', label: 'Start', icon: House },
  { to: '/letters/new', label: 'Brief', icon: FilePlus },
  { to: '/cases', label: 'Vorgänge', icon: Folder },
  { to: '/chat', label: 'Chat', icon: MessageCircle },
]

/** Shared frame of every screen: header, current page and bottom navigation. */
export default function Layout() {
  const { user, logout } = useAuth()

  return (
    <div className="app-shell">
      <header className="app-header">
        <Mail size={18} aria-hidden="true" />
        <span>Postfach Pilot</span>
        <div className="header-user">
          <span className="muted">{user?.name}</span>
          <button type="button" className="text-action" onClick={logout}>
            <LogOut size={16} aria-hidden="true" /> Abmelden
          </button>
        </div>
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