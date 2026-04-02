# IPv6 Readiness Analyzer Frontend

Single-page React + Tailwind interface for the IPv6 DNS Readiness Analyzer backend.

## Run

1. Install dependencies
   - `npm install`
2. Start development server
   - `npm run dev`
3. Build for production
   - `npm run build`

## API assumptions

- `GET /analyze?domain=example.com`
- `POST /analyze-bulk` with JSON body: `{ "domains": ["example.com", "github.com"] }`
- `POST /export/pdf` with JSON body: `{ "results": [...] }`
