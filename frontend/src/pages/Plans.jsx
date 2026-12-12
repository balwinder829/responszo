import { useState } from 'react'

export default function Plans({ userEmail, onPlanPurchased, onBackToLogin }) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const plan = {
    name: 'Pro Plan',
    price: '₹999',
    period: '/month',
    description: 'Complete Gmail lead extraction & MongoDB storage for your real estate business.',
    features: [
      'Unlimited @99acres.com lead extraction',
      'Name, Phone, Email, Property Type, BHK, Location & Price parsing',
      'MongoDB Atlas cloud storage',
      'Priority support',
    ],
  }

  const handlePurchase = async () => {
    setLoading(true)
    setError('')
    try {
      const API_URL = import.meta.env.VITE_API_URL
      const res = await fetch(`${API_URL}/api/stripe/create-checkout-session`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: userEmail }),
      })
      const data = await res.json()
      if (!res.ok) {
        setError(data.detail || 'Could not start Stripe checkout')
      } else if (data.checkout_url) {
        window.location.href = data.checkout_url
      }
    } catch {
      setError('Cannot connect to server')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="min-vh-100 d-flex align-items-center justify-content-center py-4 px-3"
      style={{
        background: 'linear-gradient(135deg, #334155 0%, #475569 50%, #1e293b 100%)',
      }}
    >
      <div className="container">
        <div className="row justify-content-center">
          <div className="col-12 col-sm-10 col-md-7 col-lg-5">
            <div
              className="card rounded-4 p-4 p-sm-5 text-white border-0 shadow-lg mx-auto"
              style={{
                maxWidth: '460px',
                background: 'rgba(255, 255, 255, 0.14)',
                backdropFilter: 'blur(24px)',
                border: '1px solid rgba(255, 255, 255, 0.28)',
              }}
            >
              <div className="d-flex justify-content-between align-items-center mb-3">
                <span className="badge bg-light text-dark rounded-pill px-3 py-1 fw-semibold">
                  RESPONSZO PLAN
                </span>
                <span className="badge bg-success rounded-pill px-3 py-1">Active Offer</span>
              </div>

              <h3 className="fw-bold mb-1">{plan.name}</h3>
              <div className="mb-3">
                <span className="display-5 fw-bold">{plan.price}</span>
                <span className="small opacity-75"> {plan.period}</span>
              </div>
              <p className="small opacity-75 mb-4">{plan.description}</p>

              {error && <div className="alert alert-danger py-2 small rounded-3">{error}</div>}

              <ul className="list-unstyled small mb-4 d-flex flex-column gap-2">
                {plan.features.map((feat) => (
                  <li key={feat}>✓ {feat}</li>
                ))}
              </ul>

              <button
                type="button"
                className="btn btn-light btn-lg w-100 fw-semibold rounded-3 text-dark shadow-sm mb-3"
                onClick={handlePurchase}
                disabled={loading}
              >
                {loading ? 'Activating...' : 'Purchase Plan →'}
              </button>

              <div className="text-center">
                <button
                  type="button"
                  className="btn btn-link text-white opacity-75 text-decoration-none small p-0"
                  onClick={onBackToLogin}
                >
                  ← Back to Sign in
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
