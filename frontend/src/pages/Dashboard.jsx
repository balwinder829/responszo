import { useEffect, useState } from 'react'

export default function Dashboard({ userEmail, onLogout }) {
  const [emails, setEmails] = useState([])
  const [selectedEmail, setSelectedEmail] = useState(null)
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)

  const fetchStoredEmails = async () => {
    try {
      const res = await fetch('http://localhost:8001/api/gmail/emails')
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

  const handleConnectGmail = async () => {
    try {
      const res = await fetch('http://localhost:8001/api/gmail/auth-url')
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
      const res = await fetch('http://localhost:8001/api/gmail/extract', { method: 'POST' })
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
    <div className="d-flex min-vh-100" style={{ backgroundColor: '#f1f5f9' }}>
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
        .lead-row:hover { background-color: #f8fafc !important; }
        .sidebar-panel { transition: width 0.3s ease, padding 0.3s ease; overflow: hidden; }
        .sidebar-btn { transition: background-color 0.2s ease, transform 0.15s ease; }
        .sidebar-btn:hover { background-color: rgba(255, 255, 255, 0.1) !important; transform: translateX(3px); }
        .modal-animate { animation: modalFadeIn 0.22s ease-out both; }
      `}</style>

      {/* Sidebar */}
      <aside
        className="sidebar-panel d-flex flex-column justify-content-between text-white shadow"
        style={{
          width: sidebarOpen ? '250px' : '80px',
          minHeight: '100vh',
          background: 'linear-gradient(180deg, #0f172a 0%, #1e293b 100%)',
          padding: sidebarOpen ? '24px 16px' : '24px 8px',
          flexShrink: 0,
        }}
      >
        <div>
          <div className="d-flex align-items-center justify-content-between mb-4 px-1">
            {sidebarOpen && (
              <span className="badge bg-primary rounded-pill px-3 py-2 fw-semibold">
                RESPONSZO
              </span>
            )}
            <button
              className="btn btn-sm btn-outline-light border-0"
              onClick={() => setSidebarOpen((prev) => !prev)}
              title="Toggle Sidebar"
            >
              {sidebarOpen ? '◀' : '▶'}
            </button>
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
          <div className="d-flex justify-content-between align-items-center mb-4 fade-slide-up">
            <div>
              <h3 className="fw-bold text-dark mb-0">Gmail Data Extractor</h3>
              <small className="text-muted">99acres.com lead management • Auto-sync active</small>
            </div>
          </div>

          <div className="row g-3 mb-4 fade-slide-up">
            <div className="col-md-4">
              <div className="card stat-card border-0 shadow-sm rounded-4 p-3">
                <div className="text-muted small fw-semibold text-uppercase">Total Leads</div>
                <div className="fs-3 fw-bold text-dark mt-1">{emails.length}</div>
              </div>
            </div>
            <div className="col-md-4">
              <div className="card stat-card border-0 shadow-sm rounded-4 p-3">
                <div className="text-muted small fw-semibold text-uppercase">With Phone Number</div>
                <div className="fs-3 fw-bold text-primary mt-1">{withPhoneCount}</div>
              </div>
            </div>
            <div className="col-md-4">
              <div className="card stat-card border-0 shadow-sm rounded-4 p-3">
                <div className="text-muted small fw-semibold text-uppercase">Source Filter</div>
                <div className="fs-5 fw-bold text-success mt-2">@99acres.com</div>
              </div>
            </div>
          </div>

          {status && (
            <div className="alert alert-info border-0 shadow-sm rounded-3 py-2 small fade-slide-up">
              {status}
            </div>
          )}

          <div className="card border-0 shadow-sm rounded-4 overflow-hidden fade-slide-up">
            <div className="card-header bg-white border-bottom py-3 px-4">
              <h6 className="fw-bold mb-0 text-dark">Extracted Leads</h6>
            </div>
            <div className="card-body p-0">
              <div className="table-responsive">
                <table className="table align-middle mb-0">
                  <thead className="table-light">
                    <tr className="small text-uppercase text-secondary">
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
                        <td colSpan="5" className="text-center text-muted py-5">
                          No 99acres leads extracted yet. Click <strong>Connect Gmail</strong> then{' '}
                          <strong>Extract Emails</strong>.
                        </td>
                      </tr>
                    ) : (
                      emails.map((item) => (
                        <tr
                          key={item.gmail_id}
                          className="lead-row"
                          style={{ cursor: 'pointer' }}
                          onClick={() => setSelectedEmail(item)}
                        >
                          <td className="ps-4 fw-semibold text-dark small">{item.name || '-'}</td>
                          <td className="small text-primary fw-medium">{item.phone || '-'}</td>
                          <td className="small">
                            {item.location ? (
                              <span className="badge bg-light text-dark border fw-normal px-2 py-1">
                                {item.location}
                              </span>
                            ) : (
                              '-'
                            )}
                          </td>
                          <td className="small text-muted">{item.date || '-'}</td>
                          <td className="pe-4 text-end">
                            <button
                              type="button"
                              className="btn btn-sm btn-outline-primary rounded-3 px-3"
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
          style={{ backgroundColor: 'rgba(15, 23, 42, 0.65)' }}
          onClick={() => setSelectedEmail(null)}
        >
          <div
            className="modal-dialog modal-lg modal-dialog-centered modal-animate"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-content border-0 shadow-lg rounded-4 overflow-hidden">
              <div
                className="modal-header text-white border-0"
                style={{ background: 'linear-gradient(90deg, #0f172a 0%, #1e293b 100%)' }}
              >
                <h5 className="modal-title fw-bold">Lead Details</h5>
                <button
                  type="button"
                  className="btn-close btn-close-white"
                  onClick={() => setSelectedEmail(null)}
                />
              </div>
              <div className="modal-body p-4">
                <div className="row g-3 small">
                  <div className="col-md-6">
                    <div className="p-3 bg-light rounded-3">
                      <div className="text-muted mb-1">Name</div>
                      <div className="fw-bold text-dark">{selectedEmail.name || '-'}</div>
                    </div>
                  </div>
                  <div className="col-md-6">
                    <div className="p-3 bg-light rounded-3">
                      <div className="text-muted mb-1">Phone Number</div>
                      <div className="fw-bold text-primary">{selectedEmail.phone || '-'}</div>
                    </div>
                  </div>
                  <div className="col-md-6">
                    <div className="p-3 bg-light rounded-3">
                      <div className="text-muted mb-1">Email</div>
                      <div className="fw-semibold text-dark">{selectedEmail.lead_email || '-'}</div>
                    </div>
                  </div>
                  <div className="col-md-6">
                    <div className="p-3 bg-light rounded-3">
                      <div className="text-muted mb-1">BHK</div>
                      <div className="fw-semibold text-dark">{selectedEmail.bhk || '-'}</div>
                    </div>
                  </div>
                  <div className="col-md-6">
                    <div className="p-3 bg-light rounded-3">
                      <div className="text-muted mb-1">Location</div>
                      <div className="fw-semibold text-dark">{selectedEmail.location || '-'}</div>
                    </div>
                  </div>
                  <div className="col-md-6">
                    <div className="p-3 bg-light rounded-3">
                      <div className="text-muted mb-1">Price</div>
                      <div className="fw-bold text-success">{selectedEmail.price || '-'}</div>
                    </div>
                  </div>
                  <div className="col-12">
                    <div className="p-3 bg-light rounded-3">
                      <div className="text-muted mb-1">Email Date &amp; Time</div>
                      <div className="fw-semibold text-dark">{selectedEmail.date || '-'}</div>
                    </div>
                  </div>
                  <div className="col-12">
                    <div className="p-3 bg-light rounded-3">
                      <div className="text-muted mb-1">Subject</div>
                      <div className="fw-semibold text-dark">{selectedEmail.subject || '-'}</div>
                    </div>
                  </div>
                  <div className="col-12">
                    <div className="text-muted mb-1 fw-semibold">Full Message</div>
                    <pre
                      className="bg-light p-3 rounded-3 mb-0 border"
                      style={{ whiteSpace: 'pre-wrap', maxHeight: '220px', overflowY: 'auto' }}
                    >
                      {selectedEmail.body || '-'}
                    </pre>
                  </div>
                </div>
              </div>
              <div className="modal-footer border-0 bg-light">
                <button
                  type="button"
                  className="btn btn-secondary rounded-3 px-4"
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
  )
}
