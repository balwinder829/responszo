import { useEffect, useState } from 'react'

export default function Dashboard({ userEmail, userPlan, authToken, onOpenPlans, onLogout }) {
  const [emails, setEmails] = useState([])
  const [selectedEmail, setSelectedEmail] = useState(null)
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)

  const isLocked = !userPlan || userPlan.status !== 'Active'

  const API_URL = import.meta.env.VITE_API_URL

  const fetchStoredEmails = async () => {
    if (isLocked) return
    try {
      const res = await fetch(`${API_URL}/api/gmail/emails`, {
        headers: { Authorization: `Bearer ${authToken}` },
      })
      const data = await res.json()
      if (res.ok) setEmails(data.emails || [])
    } catch {
      setStatus('Could not load stored emails.')
    }
  }

  useEffect(() => {
    fetchStoredEmails()
    if (window.location.search.includes('gmail=connected')) {
      setStatus('Gmail connected! Click "Extract Emails" to fetch 99acres leads.')
      window.history.replaceState({}, '', '/')
    }
  }, [])

  useEffect(() => {
    if (!status) return
    const timer = setTimeout(() => setStatus(''), 10000)
    return () => clearTimeout(timer)
  }, [status])

  const handleConnectGmail = async () => {
    try {
      const res = await fetch(`${API_URL}/api/gmail/auth-url`, {
        headers: { Authorization: `Bearer ${authToken}` },
      })
      const data = await res.json()
      if (res.ok && data.auth_url) {
        window.location.href = data.auth_url
      } else {
        setStatus(data.detail || 'Failed to get Google auth URL')
      }
    } catch {
      setStatus('Cannot connect to backend server')
    }
  }

  const handleExtract = async () => {
    setLoading(true)
    setStatus('')
    try {
      const res = await fetch(`${API_URL}/api/gmail/extract`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${authToken}` },
      })
      const data = await res.json()
      if (res.ok) {
        setEmails(data.emails || [])
        setStatus(`Extracted ${data.count} emails from 99acres.com into MongoDB.`)
      } else {
        setStatus(data.detail || 'Extraction failed')
      }
    } catch {
      setStatus('Cannot connect to backend server')
    } finally {
      setLoading(false)
    }
  }

  const withPhoneCount = emails.filter((e) => e.phone).length

  return (
    <div
      className="position-relative min-vh-100"
      style={{ background: 'linear-gradient(135deg, #334155 0%, #475569 50%, #1e293b 100%)' }}
    >
      <div
        className="d-flex min-vh-100"
        style={isLocked ? { filter: 'blur(8px)', pointerEvents: 'none', userSelect: 'none' } : undefined}
      >
      <style>{`
        @keyframes fadeSlideUp {
          from { opacity: 0; transform: translateY(14px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes modalFadeIn {
          from { opacity: 0; transform: scale(0.96); }
          to { opacity: 1; transform: scale(1); }
        }
        .fade-slide-up { animation: fadeSlideUp 0.45s ease-out both; }
        .stat-card { transition: transform 0.2s ease, box-shadow 0.2s ease; }
        .stat-card:hover { transform: translateY(-4px); box-shadow: 0 10px 25px rgba(15, 23, 42, 0.1) !important; }
        .lead-row { transition: background-color 0.15s ease, transform 0.15s ease; }
        .lead-row td, .table-dark th { background: transparent !important; }
        .lead-row:hover td { background-color: rgba(255, 255, 255, 0.08) !important; }
        .sidebar-panel { transition: width 0.3s ease, padding 0.3s ease; overflow: hidden; }
        .sidebar-btn { transition: background-color 0.2s ease, transform 0.15s ease; }
        .sidebar-btn:hover { background-color: rgba(255, 255, 255, 0.1) !important; transform: translateX(3px); }
        .modal-animate { animation: modalFadeIn 0.22s ease-out both; }
      `}</style>

      {/* Sidebar */}
      <aside
        className="sidebar-panel d-flex flex-column justify-content-between text-white"
        style={{
          width: sidebarOpen ? '250px' : '80px',
          minHeight: '100vh',
          background: 'rgba(255, 255, 255, 0.08)',
          backdropFilter: 'blur(20px)',
          WebkitBackdropFilter: 'blur(20px)',
          borderRight: '1px solid rgba(255, 255, 255, 0.18)',
          padding: sidebarOpen ? '24px 16px' : '24px 8px',
          flexShrink: 0,
        }}
      >
        <div>
         
          <div className="d-flex align-items-center justify-content-between mb-4">
            </div>
          <div className="d-flex flex-column gap-2">
            <button
              className={`btn text-white sidebar-btn rounded-3 py-2 fw-medium ${sidebarOpen ? 'text-start px-3' : 'text-center px-1 small'}`}
              style={{ backgroundColor: 'rgba(37, 99, 235, 0.25)' }}
              onClick={fetchStoredEmails}
            >
              {sidebarOpen ? 'Extracted Leads' : 'Leads'}
            </button>
            <button
              className={`btn text-white sidebar-btn rounded-3 py-2 fw-medium ${sidebarOpen ? 'text-start px-3' : 'text-center px-1 small'}`}
              onClick={handleConnectGmail}
            >
              {sidebarOpen ? 'Connect Gmail' : 'Gmail'}
            </button>
            <button
              className={`btn text-white sidebar-btn rounded-3 py-2 fw-medium ${sidebarOpen ? 'text-start px-3' : 'text-center px-1 small'}`}
              onClick={handleExtract}
              disabled={loading}
            >
              {loading ? (sidebarOpen ? 'Extracting...' : '...') : sidebarOpen ? 'Extract Emails' : 'Sync'}
            </button>
          </div>
        </div>

        <div className="border-top border-secondary pt-3">
          {sidebarOpen && (
            <div className="small text-light opacity-75 text-truncate mb-2 px-1">{userEmail}</div>
          )}
          <button
            className="btn btn-outline-light btn-sm w-100 rounded-3"
            onClick={onLogout}
          >
            {sidebarOpen ? 'Logout' : 'Exit'}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-grow-1 p-4 overflow-auto">
        <div className="container-fluid">
          <div className="d-flex justify-content-between align-items-center mb-4 fade-slide-up text-white">
            <div>
              <h3 className="fw-bold mb-0">Gmail Data Extractor</h3>
              <small className="opacity-75">99acres.com lead management</small>
            </div>
          </div>

          <div className="row g-3 mb-4 fade-slide-up">
            <div className="col-md-4">
              <div
                className="card stat-card border-0 shadow-sm rounded-4 p-3 text-white"
                style={{
                  background: 'rgba(255, 255, 255, 0.06)',
                  backdropFilter: 'blur(20px)',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                }}
              >
                <div className="small fw-semibold text-uppercase opacity-75">Total Leads</div>
                <div className="fs-3 fw-bold mt-1">{emails.length}</div>
              </div>
            </div>
            <div className="col-md-4">
              <div
                className="card stat-card border-0 shadow-sm rounded-4 p-3 text-white"
                style={{
                  background: 'rgba(255, 255, 255, 0.06)',
                  backdropFilter: 'blur(20px)',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                }}
              >
                <div className="small fw-semibold text-uppercase opacity-75">With Phone Number</div>
                <div className="fs-3 fw-bold text-white mt-1">{withPhoneCount}</div>
              </div>
            </div>
            <div className="col-md-4">
              <div
                className="card stat-card border-0 shadow-sm rounded-4 p-3 text-white"
                style={{
                  background: 'rgba(255, 255, 255, 0.06)',
                  backdropFilter: 'blur(20px)',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                }}
              >
                <div className="small fw-semibold text-uppercase opacity-75">Active Plan</div>
                <div className="fs-5 fw-bold text-white mt-2">
                  {userPlan ? `${userPlan.name} (${userPlan.price})` : 'No Plan'}
                </div>
              </div>
            </div>
          </div>

          {status && (
            <div className="alert alert-info border-0 shadow-sm rounded-3 py-2 small fade-slide-up">
              {status}
            </div>
          )}

          <div
            className="card border-0 shadow-sm rounded-4 overflow-hidden fade-slide-up text-white"
            style={{
              background: 'rgba(255, 255, 255, 0.12)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255, 255, 255, 0.2)',
            }}
          >
            <div className="card-header bg-transparent border-bottom border-white border-opacity-25 py-3 px-4">
              <h6 className="fw-bold mb-0 text-white">Extracted Leads</h6>
            </div>
            <div className="card-body p-0">
              <div className="table-responsive">
                <table className="table table-dark table-borderless align-middle mb-0" style={{ '--bs-table-bg': 'transparent' }}>
                  <thead>
                    <tr className="small text-uppercase text-white opacity-75 border-bottom border-white border-opacity-25">
                      <th className="ps-4 py-3">Name</th>
                      <th className="py-3">Number</th>
                      <th className="py-3">Location</th>
                      <th className="py-3">Email Received Date</th>
                      <th className="pe-4 py-3 text-end">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {emails.length === 0 ? (
                      <tr>
                        <td colSpan="5" className="text-center text-white opacity-75 py-5">
                          No 99acres leads extracted yet. Click <strong>Connect Gmail</strong> then{' '}
                          <strong>Extract Emails</strong>.
                        </td>
                      </tr>
                    ) : (
                      emails.map((item) => (
                        <tr
                          key={item.gmail_id}
                          className="lead-row border-bottom border-white border-opacity-10"
                          style={{ cursor: 'pointer' }}
                          onClick={() => setSelectedEmail(item)}
                        >
                          <td className="ps-4 fw-semibold text-white small">{item.name || '-'}</td>
                          <td className="small text-white fw-medium">{item.phone || '-'}</td>
                          <td className="small">
                            {item.location ? (
                              <span
                                className="badge text-white fw-normal px-2 py-1"
                                style={{ background: 'rgba(255,255,255,0.14)', border: '1px solid rgba(255,255,255,0.22)' }}
                              >
                                {item.location}
                              </span>
                            ) : (
                              '-'
                            )}
                          </td>
                          <td className="small text-white opacity-75">{item.date || '-'}</td>
                          <td className="pe-4 text-end">
                            <button
                              type="button"
                              className="btn btn-sm btn-outline-light rounded-3 px-3"
                              onClick={(e) => {
                                e.stopPropagation()
                                setSelectedEmail(item)
                              }}
                            >
                              See Full Info
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      </main>

      {selectedEmail && (
        <div
          className="modal show d-block"
          tabIndex="-1"
          style={{ backgroundColor: 'rgba(6, 19, 37, 0.55)', backdropFilter: 'blur(10px)' }}
          onClick={() => setSelectedEmail(null)}
        >
          <div
            className="modal-dialog modal-lg modal-dialog-centered modal-animate"
            onClick={(e) => e.stopPropagation()}
          >
            <div
              className="modal-content border-0 shadow-lg rounded-4 overflow-hidden text-white"
              style={{
                background: 'rgba(255, 255, 255, 0.12)',
                backdropFilter: 'blur(24px)',
                WebkitBackdropFilter: 'blur(24px)',
                border: '1px solid rgba(255, 255, 255, 0.24)',
              }}
            >
              <div className="modal-header border-bottom border-white border-opacity-25">
                <h5 className="modal-title fw-bold text-white">Lead Details</h5>
                <button
                  type="button"
                  className="btn-close btn-close-white"
                  onClick={() => setSelectedEmail(null)}
                />
              </div>
              <div className="modal-body p-4">
                <div className="row g-3 small">
                  {[
                    ['Name', selectedEmail.name],
                    ['Phone Number', selectedEmail.phone],
                    ['Email', selectedEmail.lead_email],
                    ['Property Type', selectedEmail.property_type],
                    ['BHK', selectedEmail.bhk],
                    ['Property Type', selectedEmail.property_type],
                    ['Location', selectedEmail.location],
                    ['Price', selectedEmail.price],
                  ].map(([label, val]) => (
                    <div className="col-md-6" key={label}>
                      <div
                        className="p-3 rounded-3"
                        style={{ background: 'rgba(255, 255, 255, 0.08)', border: '1px solid rgba(255, 255, 255, 0.15)' }}
                      >
                        <div className="opacity-75 mb-1">{label}</div>
                        <div className="fw-bold text-white">{val || '-'}</div>
                      </div>
                    </div>
                  ))}
                  <div className="col-12">
                    <div
                      className="p-3 rounded-3"
                      style={{ background: 'rgba(255, 255, 255, 0.08)', border: '1px solid rgba(255, 255, 255, 0.15)' }}
                    >
                      <div className="opacity-75 mb-1">Email Date &amp; Time</div>
                      <div className="fw-semibold text-white">{selectedEmail.date || '-'}</div>
                    </div>
                  </div>
                  <div className="col-12">property_type: {selectedEmail.property_type || '-'}</div>
                    
                  <div className="col-12">
                    <div
                      className="p-3 rounded-3"
                      style={{ background: 'rgba(255, 255, 255, 0.08)', border: '1px solid rgba(255, 255, 255, 0.15)' }}
                    >
                      <div className="opacity-75 mb-1">Subject</div>
                      <div className="fw-semibold text-white">{selectedEmail.subject || '-'}</div>
                    </div>
                  </div>
                  <div className="col-12">
                    <div className="opacity-75 mb-1 fw-semibold">Full Message</div>
                    <pre
                      className="p-3 rounded-3 mb-0 text-white"
                      style={{
                        whiteSpace: 'pre-wrap',
                        maxHeight: '220px',
                        overflowY: 'auto',
                        background: 'rgba(255, 255, 255, 0.08)',
                        border: '1px solid rgba(255, 255, 255, 0.15)',
                      }}
                    >
                      {selectedEmail.body || '-'}
                    </pre>
                  </div>
                </div>
              </div>
              <div className="modal-footer border-top border-white border-opacity-25">
                <button
                  type="button"
                  className="btn btn-light rounded-3 px-4 fw-semibold text-dark"
                  onClick={() => setSelectedEmail(null)}
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
      </div>

      {isLocked && (
        <div
          className="position-fixed top-0 start-0 w-100 h-100 d-flex align-items-center justify-content-center px-3"
          style={{
            background: 'rgba(6, 19, 37, 0.55)',
            backdropFilter: 'blur(18px)',
            WebkitBackdropFilter: 'blur(18px)',
            zIndex: 1050,
          }}
        >
          <div
            className="modal-animate rounded-4 p-4 p-sm-5 text-center text-white shadow-lg"
            style={{
              maxWidth: '420px',
              width: '100%',
              background: 'rgba(255, 255, 255, 0.12)',
              backdropFilter: 'blur(24px)',
              WebkitBackdropFilter: 'blur(24px)',
              border: '1px solid rgba(255, 255, 255, 0.24)',
            }}
          >
            <div
              className="mx-auto mb-3 d-flex align-items-center justify-content-center rounded-circle"
              style={{
                width: '72px',
                height: '72px',
                background: 'rgba(255, 255, 255, 0.14)',
                border: '1px solid rgba(255, 255, 255, 0.25)',
              }}
            >
              <svg
                width="30"
                height="30"
                viewBox="0 0 24 24"
                fill="none"
                stroke="#ffffff"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                <path d="M7 11V7a5 5 0 0 1 10 0v4" />
              </svg>
            </div>
            <h4 className="fw-bold mb-1">Dashboard Locked</h4>
            <p className="small opacity-75 mb-4">
              {userEmail} — Complete your plan payment to unlock.
            </p>
            <button
              type="button"
              className="btn btn-light btn-lg w-100 fw-semibold rounded-pill text-dark shadow-sm mb-2"
              onClick={onOpenPlans}
            >
              Purchase Plan →
            </button>
            <button
              type="button"
              className="btn btn-link text-white opacity-75 text-decoration-none btn-sm w-100"
              onClick={onLogout}
            >
              Logout
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
