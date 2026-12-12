import { useEffect, useState } from 'react'
import Dashboard from './pages/Dashboard.jsx'
import Login from './pages/Login.jsx'
import Plans from './pages/Plans.jsx'
import Register from './pages/Register.jsx'

export default function App() {
  const [userEmail, setUserEmail] = useState(() => localStorage.getItem('userEmail') || '')
  const [authToken, setAuthToken] = useState(() => localStorage.getItem('authToken') || '')
  const [userPlan, setUserPlan] = useState(() => {
    const saved = localStorage.getItem('userPlan')
    return saved ? JSON.parse(saved) : null
  })
  const [pendingEmail, setPendingEmail] = useState('')
  const [view, setView] = useState('login')

  const handleLoginSuccess = (email, plan = null, token = '') => {
    localStorage.setItem('userEmail', email)
    if (token) {
      localStorage.setItem('authToken', token)
      setAuthToken(token)
    }
    if (plan) {
      localStorage.setItem('userPlan', JSON.stringify(plan))
    } else {
      localStorage.removeItem('userPlan')
    }
    setUserEmail(email)
    setUserPlan(plan)
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const sessionId = params.get('stripe_session_id')
    if (sessionId) {
      window.history.replaceState({}, '', '/')
      const API_URL = import.meta.env.VITE_API_URL
      fetch(`${API_URL}/api/stripe/verify-session`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId }),
      })
        .then((res) => res.json())
        .then((data) => {
          if (data.email && data.plan) {
            handleLoginSuccess(data.email, data.plan, data.access_token)
            setView('dashboard')
          }
        })
        .catch(() => {})
    }
  }, [])

  const handleLogout = () => {
    localStorage.removeItem('userEmail')
    localStorage.removeItem('authToken')
    localStorage.removeItem('userPlan')
    setUserEmail('')
    setAuthToken('')
    setUserPlan(null)
    setView('login')
  }

  if (!userEmail) {
    if (view === 'plans') {
      return (
        <Plans
          userEmail={pendingEmail}
          onPlanPurchased={(email, plan, token) => handleLoginSuccess(email, plan, token)}
          onBackToLogin={() => setView('login')}
        />
      )
    }
    if (view === 'register') {
      return (
        <Register
          onSwitchToLogin={() => setView('login')}
          onRegisterSuccess={(email) => {
            setPendingEmail(email)
            setView('plans')
          }}
        />
      )
    }
    return (
      <Login
        onLoginSuccess={handleLoginSuccess}
        onSwitchToRegister={() => setView('register')}
      />
    )
  }

  if (view === 'plans') {
    return (
      <Plans
        userEmail={userEmail}
        onPlanPurchased={(email, plan, token) => {
          handleLoginSuccess(email, plan, token)
          setView('dashboard')
        }}
        onBackToLogin={handleLogout}
      />
    )
  }

  return (
    <Dashboard
      userEmail={userEmail}
      userPlan={userPlan}
      authToken={authToken}
      onOpenPlans={() => setView('plans')}
      onLogout={handleLogout}
    />
  )
}
