import { useState } from 'react'

export default function Login({ onLoginSuccess, onSwitchToRegister }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [status, setStatus] = useState({ type: '', message: '' })
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setStatus({ type: '', message: '' })
    setLoading(true)

    try {
      const API_URL = import.meta.env.VITE_API_URL
      const response = await fetch(`${API_URL}/api/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      })

      const data = await response.json()

      if (!response.ok) {
        setStatus({ type: 'danger', message: data.detail || 'Login failed' })
      } else {
        onLoginSuccess(data.email, data.plan || null, data.access_token)
      }
    } catch {
      setStatus({ type: 'danger', message: 'Cannot connect to server' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="min-vh-100 d-flex align-items-center position-relative overflow-hidden px-3 py-3"
      style={{
        background: 'linear-gradient(135deg, #334155 0%, #475569 50%, #1e293b 100%)',
      }}
    >
      <style>{`
        @keyframes cardEnter {
          from { opacity: 0; transform: translateY(20px) scale(0.98); }
          to { opacity: 1; transform: translateY(0) scale(1); }
        }
        .glass-card {
          animation: cardEnter 0.5s cubic-bezier(0.16, 1, 0.3, 1) both;
          background: rgba(255, 255, 255, 0.12);
          backdrop-filter: blur(24px);
          -webkit-backdrop-filter: blur(24px);
          border: 1px solid rgba(255, 255, 255, 0.24);
        }
        .glass-input {
          background: rgba(255, 255, 255, 0.14) !important;
          border: 1px solid rgba(255, 255, 255, 0.25) !important;
          color: #ffffff !important;
        }
        .glass-input::placeholder { color: rgba(255, 255, 255, 0.65) !important; }
        .glass-input:focus {
          background: rgba(255, 255, 255, 0.2) !important;
          box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.2) !important;
        }
      `}</style>

      <div className="container position-relative" style={{ zIndex: 2 }}>
        <div className="row justify-content-center">
          <div className="col-12 col-sm-10 col-md-7 col-lg-5">
            <div className="glass-card rounded-4 p-4 p-sm-5 text-white shadow-lg mx-auto" style={{ maxWidth: '460px' }}>
              <h3 className="fw-bold mb-1">Sign in</h3>
              <p className="small opacity-75 mb-4">Good to see you again.</p>

              {status.message && (
                <div className={`alert alert-${status.type} py-2 small rounded-3`} role="alert">
                  {status.message}
                </div>
              )}

              <form onSubmit={handleSubmit} noValidate>
                <div className="mb-3">
                  <label htmlFor="email" className="form-label small fw-medium opacity-90">
                    Email address
                  </label>
                  <input
                    id="email"
                    type="email"
                    className="form-control form-control-lg fs-6 rounded-3 glass-input"
                    placeholder="Enter your email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>

                <div className="mb-4">
                  <label htmlFor="password" className="form-label small fw-medium opacity-90">
                    Password
                  </label>
                  <div className="input-group">
                    <input
                      id="password"
                      type={showPassword ? 'text' : 'password'}
                      className="form-control form-control-lg fs-6 rounded-start-3 glass-input"
                      placeholder="Enter your password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                    />
                    <button
                      type="button"
                      className="btn glass-input rounded-end-3 px-3 small"
                      onClick={() => setShowPassword((prev) => !prev)}
                    >
                      {showPassword ? 'Hide' : 'Show'}
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  className="btn btn-light btn-lg w-100 fs-6 fw-semibold rounded-3 text-dark shadow-sm mb-4"
                  disabled={loading}
                >
                  {loading ? 'Signing in...' : 'Sign in →'}
                </button>
              </form>

              <div className="d-flex align-items-baseline justify-content-center gap-1 small opacity-90">
                <span>New to Responszo?</span>
                <button
                  type="button"
                  className="btn btn-link btn-sm p-0 text-white fw-semibold align-baseline"
                  onClick={onSwitchToRegister}
                >
                  Create an account
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
