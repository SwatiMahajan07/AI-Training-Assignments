// Minimal local server for the Log Analyzer.
// - Serves log-analyzer.html at http://localhost:3000
// - Proxies POST /api/analyze to Groq's API, so the browser never talks
//   to api.groq.com directly (avoids the CORS error) and the API key
//   never has to live in client-side JS.
//
// Requires Node.js 18+ (for built-in fetch). No npm install needed.
//
// Run:
//   GROQ_API_KEY=your_key_here node server.js      (macOS/Linux)
//   set GROQ_API_KEY=your_key_here && node server.js   (Windows cmd)
//   $env:GROQ_API_KEY="your_key_here"; node server.js  (Windows PowerShell)

//   This is a project to analyze logs using Groq API.
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = process.env.PORT || 3000;
const GROQ_API_KEY = process.env.GROQ_API_KEY;
const GROQ_ENDPOINT = 'https://api.groq.com/openai/v1/chat/completions';

const SYSTEM_PROMPT = `You are an expert Site Reliability Engineer performing log triage.
You will be given a block of raw application/system logs that may contain one or more distinct errors, warnings, or incidents.

Identify each DISTINCT issue in the text (do not repeat the same underlying issue twice). For each one, determine:
- log_snippet: the short relevant excerpt (max ~2 lines) that this analysis refers to
- severity: exactly one of "Critical", "High", "Medium", "Low", "Info"
- error_category: a short category label, e.g. "Database", "Network", "Memory", "Authentication", "Null Reference", "Timeout", "Configuration", "Application Logic", "Infrastructure", "Rate Limiting", etc.
- root_cause: a concise (1-3 sentence) explanation of the most likely underlying cause, grounded in the evidence in the log
- debugging_suggestions: an array of 3-5 concrete, actionable next steps an engineer should take to confirm and fix the issue

Respond with ONLY a JSON object of this exact shape, no prose, no markdown fences:
{"issues": [{"log_snippet": "...", "severity": "...", "error_category": "...", "root_cause": "...", "debugging_suggestions": ["...", "..."]}]}`;

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = '';
    req.on('data', chunk => (data += chunk));
    req.on('end', () => resolve(data));
    req.on('error', reject);
  });
}

const server = http.createServer(async (req, res) => {
  // Serve the app
  if (req.method === 'GET' && (req.url === '/' || req.url === '/index.html')) {
    try {
      const html = fs.readFileSync(path.join(__dirname, 'log-analyzer.html'));
      res.writeHead(200, { 'Content-Type': 'text/html' });
      res.end(html);
    } catch (e) {
      res.writeHead(500);
      res.end('log-analyzer.html not found next to server.js');
    }
    return;
  }

  // Proxy the analysis request to Groq
  if (req.method === 'POST' && req.url === '/api/analyze') {
    if (!GROQ_API_KEY) {
      res.writeHead(500, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ error: { message: 'GROQ_API_KEY is not set on the server. Restart with GROQ_API_KEY=your_key node server.js' } }));
      return;
    }

    try {
      const body = JSON.parse(await readBody(req));
      const { model, logText } = body;

      const groqRes = await fetch(GROQ_ENDPOINT, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${GROQ_API_KEY}`
        },
        body: JSON.stringify({
          model,
          temperature: 0.2,
          response_format: { type: 'json_object' },
          messages: [
            { role: 'system', content: SYSTEM_PROMPT },
            { role: 'user', content: logText }
          ]
        })
      });

      const data = await groqRes.text();
      res.writeHead(groqRes.status, { 'Content-Type': 'application/json' });
      res.end(data);
    } catch (err) {
      res.writeHead(500, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ error: { message: err.message } }));
    }
    return;
  }

  res.writeHead(404, { 'Content-Type': 'text/plain' });
  res.end('Not found');
});

server.listen(PORT, () => {
  console.log(`Log Analyzer running at http://localhost:${PORT}`);
  if (!GROQ_API_KEY) {
    console.warn('WARNING: GROQ_API_KEY environment variable is not set — requests will fail until it is.');
  }
});
