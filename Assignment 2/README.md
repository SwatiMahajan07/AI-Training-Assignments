# Log Analyzer — setup

Why: Groq's API doesn't allow direct browser calls (no CORS headers), so the
page can't call `api.groq.com` on its own. `server.js` is a tiny local server
that serves the page **and** forwards analysis requests to Groq, so
everything runs on the same origin and your API key stays server-side.

## Requirements
- Node.js 18 or newer (for built-in `fetch`). Check with `node -v`.
- A Groq API key from https://console.groq.com

## Run it

1. Put `server.js` and `log-analyzer.html` in the same folder.
2. Start the server with your key set as an environment variable:

   **macOS / Linux**
   ```
   GROQ_API_KEY=your_key_here node server.js
   ```

   **Windows (cmd)**
   ```
   set GROQ_API_KEY=your_key_here
   node server.js
   ```

   **Windows (PowerShell)**
   ```
   $env:GROQ_API_KEY="your_key_here"
   node server.js
   ```

3. Open **http://localhost:3000** in your browser (not the HTML file directly — it must be loaded through the server so `/api/analyze` resolves).
4. Click "Load Sample" then "Analyze Logs" to try it, or paste your own logs.

## Troubleshooting
- **"Could not reach local server"** — server.js isn't running, or you opened the .html file directly instead of http://localhost:3000.
- **"GROQ_API_KEY is not set on the server"** — restart with the env var set as shown above.
- **401 from Groq** — the key is invalid/expired; generate a new one in the Groq console.
- **429** — you're rate limited; wait and retry.
