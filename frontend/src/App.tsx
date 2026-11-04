import { BrowserRouter, Route, Routes } from 'react-router'
import Layout from './components/Layout'
import DashboardPage from './pages/DashboardPage'
import CaseDetailPage from './pages/CaseDetailPage'
import CasesPage from './pages/CasesPage'
import AddLetterPage from './pages/AddLetterPage'
import ChatPage from './pages/ChatPage'

// Temporary: replaced as each screen is built
function Placeholder({ title }: { title: string }) {
  return <h1>{title}</h1>
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/letters/new" element={<AddLetterPage/>} />
          <Route path="/cases" element={<CasesPage />} />
          <Route path="/cases/:id" element={<CaseDetailPage />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="*" element={<Placeholder title="Seite nicht gefunden" />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}