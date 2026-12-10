"""Simple browser dashboard at GET / for copying brand email links and testing bot isolation."""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["Dashboard"])

_DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Multi-Brand WhatsApp Bot</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 900px; margin: 32px auto; padding: 0 16px; color: #1f2937; background: #f9fafb; }
    h1 { margin-bottom: 4px; }
    .sub { color: #4b5563; margin-bottom: 24px; }
    .card { background: #fff; border: 1px solid #e5e7eb; border-radius: 10px; padding: 16px; margin-bottom: 16px; box-shadow: 0 1px 2px rgba(0,0,0,0.04); }
    .brand-row { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 0; border-bottom: 1px solid #f3f4f6; }
    .brand-row:last-child { border-bottom: none; }
    .pill { display: inline-block; background: #ecfdf5; color: #065f46; padding: 2px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; }
    button { background: #2563eb; color: #fff; border: none; border-radius: 6px; padding: 8px 12px; cursor: pointer; font-weight: 600; }
    button.secondary { background: #059669; }
    button.ghost { background: #e5e7eb; color: #111827; }
    input, select { padding: 8px 10px; border: 1px solid #d1d5db; border-radius: 6px; font-size: 14px; }
    .chat-box { background: #f3f4f6; border-radius: 8px; padding: 12px; min-height: 110px; white-space: pre-wrap; margin-top: 12px; }
    .btn-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
    a { color: #2563eb; }
  </style>
</head>
<body>
  <h1>Multi-Brand WhatsApp Bot</h1>
  <p class="sub">Each brand has its own WhatsApp number, direct email link, and strictly isolated data. <a href="/docs" target="_blank">Open API Docs (/docs)</a></p>

  <div class="card">
    <h3>Brand WhatsApp Links (for Emails)</h3>
    <div id="brands-list">Loading brands...</div>
  </div>

  <div class="card">
    <h3>Test Brand Isolation Locally</h3>
    <div style="display:flex; flex-wrap:wrap; gap:8px; align-items:center;">
      <select id="brand-select"></select>
      <input id="user-phone" value="919111111111" placeholder="User phone" />
      <input id="chat-input" style="flex:1; min-width:220px;" placeholder="Type 'hi' or ask a question (e.g. Seltos ground clearance)" />
      <button id="send-btn">Send</button>
    </div>
    <div id="chat-output" class="chat-box">Select a brand and send a message to test isolation.</div>
    <div id="interactive-actions" class="btn-row"></div>
  </div>

  <script>
    const brandsListEl = document.getElementById("brands-list");
    const brandSelectEl = document.getElementById("brand-select");
    const chatOutputEl = document.getElementById("chat-output");
    const actionsEl = document.getElementById("interactive-actions");
    const inputEl = document.getElementById("chat-input");

    async function loadBrands() {
      const res = await fetch("/brands");
      const brands = await res.json();
      brandsListEl.textContent = "";
      brandSelectEl.textContent = "";

      for (const b of brands) {
        const opt = document.createElement("option");
        opt.value = b.slug;
        opt.textContent = b.name + " (" + b.whatsapp_display_number + ")";
        brandSelectEl.appendChild(opt);

        const row = document.createElement("div");
        row.className = "brand-row";

        const left = document.createElement("div");
        const title = document.createElement("strong");
        title.textContent = b.name + " ";
        const link = document.createElement("a");
        link.className = "pill";
        link.href = b.wa_link;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = b.wa_link;
        left.appendChild(title);
        left.appendChild(link);

        const right = document.createElement("div");
        right.style.display = "flex";
        right.style.gap = "8px";

        const openBtn = document.createElement("a");
        openBtn.href = b.wa_link;
        openBtn.target = "_blank";
        openBtn.rel = "noopener noreferrer";
        openBtn.textContent = "Open WhatsApp";
        openBtn.style.cssText = "background:#25D366;color:#fff;padding:8px 12px;border-radius:6px;text-decoration:none;font-weight:600;font-size:13px;";

        const copyUrlBtn = document.createElement("button");
        copyUrlBtn.textContent = "Copy wa.me Link";
        copyUrlBtn.onclick = () => navigator.clipboard.writeText(b.wa_link);

        const copyHtmlBtn = document.createElement("button");
        copyHtmlBtn.className = "secondary";
        copyHtmlBtn.textContent = "Copy Email HTML";
        copyHtmlBtn.onclick = () => navigator.clipboard.writeText(b.email_html_snippet);

        right.appendChild(openBtn);
        right.appendChild(copyUrlBtn);
        right.appendChild(copyHtmlBtn);
        row.appendChild(left);
        row.appendChild(right);
        brandsListEl.appendChild(row);
      }
    }

    async function sendChat(message, interactiveId = null) {
      const res = await fetch("/simulate/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          brand_slug: brandSelectEl.value,
          user_phone: document.getElementById("user-phone").value || "919111111111",
          message: message || "hi",
          interactive_id: interactiveId
        })
      });
      const data = await res.json();
      const reply = data.whatsapp_reply || {};
      actionsEl.textContent = "";

      if (reply.type === "text") {
        chatOutputEl.textContent = "[" + data.brand.toUpperCase() + " BOT]\n" + reply.text.body;
        return;
      }

      const interactive = reply.interactive || {};
      chatOutputEl.textContent = "[" + data.brand.toUpperCase() + " BOT]\n" + (interactive.body ? interactive.body.text : JSON.stringify(reply));

      if (interactive.type === "button") {
        for (const btn of (interactive.action?.buttons || [])) {
          const el = document.createElement("button");
          el.className = "ghost";
          el.textContent = btn.reply.title;
          el.onclick = () => sendChat(btn.reply.title, btn.reply.id);
          actionsEl.appendChild(el);
        }
      } else if (interactive.type === "list") {
        for (const sec of (interactive.action?.sections || [])) {
          for (const row of (sec.rows || [])) {
            const el = document.createElement("button");
            el.className = "ghost";
            el.textContent = row.title + " (" + row.description + ")";
            el.onclick = () => sendChat(row.title, row.id);
            actionsEl.appendChild(el);
          }
        }
      }
    }

    document.getElementById("send-btn").onclick = () => {
      const msg = inputEl.value.trim() || "hi";
      inputEl.value = "";
      sendChat(msg);
    };
    inputEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter") document.getElementById("send-btn").click();
    });

    loadBrands();
  </script>
</body>
</html>
"""


@router.get("/", response_class=HTMLResponse)
def dashboard() -> HTMLResponse:
    """Serve the interactive multi-brand bot dashboard."""
    return HTMLResponse(content=_DASHBOARD_HTML)
