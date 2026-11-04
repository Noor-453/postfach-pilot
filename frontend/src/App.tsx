import { BrowserRouter, Route, Routes } from 'react-router'
import Layout from './components/Layout'
import DashboardPage from './pages/DashboardPage'
import CaseDetailPage from './pages/CaseDetailPage'
import CasesPage from './pages/CasesPage'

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
          <Route path="/letters/new" element={<Placeholder title="Brief hinzufügen" />} />
          <Route path="/cases" element={<CasesPage />} />
          <Route path="/cases/:id" element={<CaseDetailPage />} />
          <Route path="/chat" element={<Placeholder title="Chat" />} />
          <Route path="*" element={<Placeholder title="Seite nicht gefunden" />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}