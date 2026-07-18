// Vercel serverless function — proxies Claude calls so the API key stays server-side.
// Set ANTHROPIC_API_KEY in your Vercel project (Settings → Environment Variables).
// The browser posts an Anthropic /v1/messages payload here; we forward it with the key.

const ALLOWED_MODELS = new Set(['claude-sonnet-5', 'claude-haiku-4-5', 'claude-opus-4-8']);

module.exports = async (req, res) => {
  if (req.method !== 'POST') { res.status(405).json({ error: 'POST only' }); return; }
  const key = process.env.ANTHROPIC_API_KEY;
  if (!key) { res.status(500).json({ error: 'Server missing ANTHROPIC_API_KEY env var' }); return; }

  // Read + parse body (Vercel may or may not pre-parse depending on runtime).
  let body = req.body;
  if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = null; } }
  if (!body || typeof body !== 'object') {
    body = await new Promise(resolve => {
      let d = ''; req.on('data', c => (d += c)); req.on('end', () => { try { resolve(JSON.parse(d)); } catch (e) { resolve(null); } });
    });
  }
  if (!body) { res.status(400).json({ error: 'Invalid JSON body' }); return; }
  if (body.model && !ALLOWED_MODELS.has(body.model)) { res.status(400).json({ error: 'Model not allowed: ' + body.model }); return; }

  try {
    const r = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'x-api-key': key, 'anthropic-version': '2023-06-01' },
      body: JSON.stringify(body)
    });
    const data = await r.json();
    res.status(r.status).json(data);
  } catch (e) {
    res.status(502).json({ error: 'Upstream error: ' + String(e && e.message || e) });
  }
};
