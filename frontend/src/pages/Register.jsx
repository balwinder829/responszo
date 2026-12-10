import { useState } from 'react'

export default function Register({ onSwitchToLogin }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [status, setStatus] = useState({ type: '', message: '' })
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setStatus({ type: '', message: '' })

    if (password !== confirmPassword) {
      setStatus({ type: 'danger', message: 'Passwords do not match' })
      return
    }

    setLoading(true)
    try {
      const response = await fetch('http://localhost:8001/api/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      })

      const data = await response.json()

      if (!response.ok) {
        setStatus({ type: 'danger', message: data.detail || 'Registration failed' })
      } else {
        setStatus({ type: 'success', message: 'Account created! You can now sign in.' })
        setEmail('')
        setPassword('')
        setConfirmPassword('')
      }
    } catch {
      setStatus({ type: 'danger', message: 'Cannot connect to server' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="min-vh-100 d-flex align-items-center justify-content-center px-3"
      style={{
        background: 'linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #0f172a 100%)',
      }}
    >
      <div
        className="card border-0 shadow-lg rounded-4 overflow-hidden"
        style={{
          maxWidth: '430px',
          width: '100%',
          backgroundColor: '#ffffff',
        }}
      >
        <div
          className="px-4 py-4 text-white text-center"
          style={{
            background: 'linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%)',
          }}
        >
          <span className="badge bg-white text-primary fw-semibold px-3 py-1 rounded-pill mb-2">
            RESPONSZO
          </span>
          <h3 className="fw-bold mb-1">Create Account</h3>
          <p className="small mb-0 opacity-75">Register for Gmail Data Extractor</p>
        </div>

        <div className="card-body p-4 p-sm-5">
          {status.message && (
            <div className={`alert alert-${status.type} py-2 small rounded-3`} role="alert">
              {status.message}
            </div>
          )}

          <form onSubmit={handleSubmit}>
            <div className="mb-3">
              <label htmlFor="reg-email" className="form-label fw-semibold small text-secondary">
                Email Address
              </label>
              <input
                id="reg-email"
                type="email"
                className="form-control form-control-lg fs-6 rounded-3 bg-light border-0"
                placeholder="name@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="mb-3">
              <label htmlFor="reg-password" className="form-label fw-semibold small text-secondary">
                Password
              </label>
              <div className="input-group">
                <input
                  id="reg-password"
                  type={showPassword ? 'text' : 'password'}
                  className="form-control form-control-lg fs-6 rounded-start-3 bg-light border-0"
                  placeholder="Create a password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
                <button
                  type="button"
                  className="btn btn-light border-0 text-secondary fw-medium rounded-end-3 px-3"
                  onClick={() => setShowPassword((prev) => !prev)}
                >
                  {showPassword ? 'Hide' : 'Show'}
                </button>
              </div>
            </div>

            <div className="mb-4">
              <label htmlFor="reg-confirm" className="form-label fw-semibold small text-secondary">
                Confirm Password
              </label>
              <input
                id="reg-confirm"
                type={showPassword ? 'text' : 'password'}
                className="form-control form-control-lg fs-6 rounded-3 bg-light border-0"
                placeholder="Confirm your password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary btn-lg w-100 fs-6 fw-semibold rounded-3 shadow-sm mb-3"
              disabled={loading}
            >
              {loading ? 'Creating account...' : 'Register'}
            </button>
          </form>

          <div className="text-center small text-muted">
            Already have an account?{' '}
            <button
              type="button"
              className="btn btn-link btn-sm p-0 fw-semibold text-decoration-none"
              onClick={onSwitchToLogin}
            >
              Sign In
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
