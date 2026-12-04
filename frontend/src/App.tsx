import { BrowserRouter, Route, Routes } from 'react-router'
import Layout from './components/Layout'
import RequireAuth from './components/RequireAuth'
import AuthProvider from './auth/AuthProvider'
import DashboardPage from './pages/DashboardPage'
import CaseDetailPage from './pages/CaseDetailPage'
import CasesPage from './pages/CasesPage'
import AddLetterPage from './pages/AddLetterPage'
import ChatPage from './pages/ChatPage'
import LoginPage from './pages/LoginPage'
import ProfilePage from './pages/ProfilePage'

// Temporary: replaced as each screen is built
function Placeholder({ title }: { title: string }) {
  return <h1>{title}</h1>
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Open to everyone */}
          <Route path="/login" element={<LoginPage />} />

          {/* Everything else only after login (F1, NF1) */}
          <Route element={<RequireAuth />}>
            <Route element={<Layout />}>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/letters/new" element={<AddLetterPage />} />
              <Route path="/cases" element={<CasesPage />} />
              <Route path="/cases/:id" element={<CaseDetailPage />} />
              <Route path="/chat" element={<ChatPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="*" element={<Placeholder title="Seite nicht gefunden" />} />
            </Route>
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}