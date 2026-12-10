import { useState } from 'react'
import Dashboard from './pages/Dashboard.jsx'
import Login from './pages/Login.jsx'
import Register from './pages/Register.jsx'

export default function App() {
  const [userEmail, setUserEmail] = useState(() => localStorage.getItem('userEmail') || '')
  const [showRegister, setShowRegister] = useState(false)

  const handleLoginSuccess = (email) => {
    localStorage.setItem('userEmail', email)
    setUserEmail(email)
  }

  const handleLogout = () => {
    localStorage.removeItem('userEmail')
    setUserEmail('')
  }

  if (!userEmail) {
    if (showRegister) {
      return <Register onSwitchToLogin={() => setShowRegister(false)} />
    }
    return (
      <Login
        onLoginSuccess={handleLoginSuccess}
        onSwitchToRegister={() => setShowRegister(true)}
      />
    )
  }

  return <Dashboard userEmail={userEmail} onLogout={handleLogout} />
}
