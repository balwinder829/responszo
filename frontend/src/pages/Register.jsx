import { useState } from 'react'

export default function Register({ onSwitchToLogin, onRegisterSuccess }) {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [status, setStatus] = useState({ type: '', message: '' })
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setStatus({ type: '', message: '' })

    setLoading(true)
    try {
      const API_URL = import.meta.env.VITE_API_URL
      const response = await fetch(`${API_URL}/api/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name,
          email,
          phone,
          password,
          confirm_password: confirmPassword,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        setStatus({ type: 'danger', message: data.detail || 'Registration failed' })
      } else {
        onRegisterSuccess(data.email)
      }
    } catch {
      setStatus({ type: 'danger', message: 'Cannot connect to server' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="min-vh-100 d-flex align-items-center position-relative overflow-hidden px-3 py-2"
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
            <div className="glass-card rounded-4 p-4 text-white shadow-lg mx-auto" style={{ maxWidth: '460px' }}>
              <h3 className="fw-bold mb-1">Create account</h3>
              <p className="small opacity-75 mb-3">Get started with Responszo.</p>

              {status.message && (
                <div className={`alert alert-${status.type} py-2 small rounded-3`} role="alert">
                  {status.message}
                </div>
              )}

              <form onSubmit={handleSubmit} noValidate>
                <div className="mb-3">
                  <label htmlFor="reg-name" className="form-label small fw-medium opacity-90">
                    Full Name
                  </label>
                  <input
                    id="reg-name"
                    type="text"
                    className="form-control fs-6 rounded-3 glass-input"
                    placeholder="Full Name"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </div>

                <div className="row g-2 mb-3">
                  <div className="col-sm-6">
                    <label htmlFor="reg-email" className="form-label small fw-medium opacity-90">
                      Email address
                    </label>
                    <input
                      id="reg-email"
                      type="email"
                      className="form-control fs-6 rounded-3 glass-input"
                      placeholder="Enter your email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      />
                  </div>
                  <div className="col-sm-6">
                    <label htmlFor="reg-phone" className="form-label small fw-medium opacity-90">
                      Phone Number
                    </label>
                    <input
                      id="reg-phone"
                      type="tel"
                      className="form-control fs-6 rounded-3 glass-input"
                      placeholder="Enter your phone no."
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      />
                  </div>
                </div>

                <div className="mb-3">
                  <label htmlFor="reg-password" className="form-label small fw-medium opacity-90">
                    Password
                  </label>
                  <div className="input-group">
                    <input
                      id="reg-password"
                      type={showPassword ? 'text' : 'password'}
                      className="form-control fs-6 rounded-start-3 glass-input"
                      placeholder="Create a password"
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

                <div className="mb-4">
                  <label htmlFor="reg-confirm" className="form-label small fw-medium opacity-90">
                    Confirm Password
                  </label>
                  <input
                    id="reg-confirm"
                    type={showPassword ? 'text' : 'password'}
                    className="form-control fs-6 rounded-3 glass-input"
                    placeholder="Confirm your password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                  />
                </div>

                <button
                  type="submit"
                  className="btn btn-light btn-lg w-100 fs-6 fw-semibold rounded-3 text-dark shadow-sm mb-3"
                  disabled={loading}
                >
                  {loading ? 'Creating account...' : 'Create account →'}
                </button>
              </form>

              <div className="d-flex align-items-baseline justify-content-center gap-1 small opacity-90">
                <span>Already have an account?</span>
                <button
                  type="button"
                  className="btn btn-link btn-sm p-0 text-white fw-semibold align-baseline"
                  onClick={onSwitchToLogin}
                >
                  Sign in
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
