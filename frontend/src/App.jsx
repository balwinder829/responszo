import { useState } from 'react'
import Dashboard from './pages/Dashboard.jsx'
import Login from './pages/Login.jsx'

export default function App() {
  const [userEmail, setUserEmail] = useState(() => localStorage.getItem('userEmail') || '')

  const handleLoginSuccess = (email) => {
    localStorage.setItem('userEmail', email)
    setUserEmail(email)
  }

  const handleLogout = () => {
    localStorage.removeItem('userEmail')
    setUserEmail('')
  }

  if (!userEmail) {
    return <Login onLoginSuccess={handleLoginSuccess} />
  }

  return <Dashboard userEmail={userEmail} onLogout={handleLogout} />
}
