import { Link, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { RequireAuth } from './components/RequireAuth'
import { AuthPage } from './pages/AuthPage'
import { EstimatePage } from './pages/EstimatePage'
import { PoliciesPage } from './pages/PoliciesPage'
import { ReviewPage } from './pages/ReviewPage'
import './pages/estimate.css'
import './pages/review.css'

function NotFound() {
  return (
    <div className="container">
      <h1>Page not found</h1>
      <Link to="/">Back to your policies</Link>
    </div>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage mode="login" />} />
      <Route path="/register" element={<AuthPage mode="register" />} />
      <Route element={<RequireAuth />}>
        <Route element={<Layout />}>
          <Route index element={<PoliciesPage />} />
          <Route path="policies/:id/review" element={<ReviewPage />} />
          <Route path="policies/:id/estimate" element={<EstimatePage />} />
        </Route>
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  )
}