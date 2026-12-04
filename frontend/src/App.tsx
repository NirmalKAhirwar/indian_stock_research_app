import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Screener from './pages/Screener'
import Compare from './pages/Compare'
import Playbook from './pages/Playbook'

// Recharts is heavy; keep it out of the initial bundle.
const CompanyPage = lazy(() => import('./pages/CompanyPage'))

function PageFallback() {
  return <div className="py-20 text-center text-sm text-slate-500">Loading…</div>
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/screener" element={<Screener />} />
        <Route
          path="/company/:id"
          element={
            <Suspense fallback={<PageFallback />}>
              <CompanyPage />
            </Suspense>
          }
        />
        <Route path="/compare" element={<Compare />} />
        <Route path="/playbook" element={<Playbook />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
