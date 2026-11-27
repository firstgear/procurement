# Frontend — Next-Gen IT Procurement

Vite + React + TypeScript + Tailwind (shadcn-style components) single-page app.
It talks to the FastAPI backend in `../` under `/api`.

```bash
npm install
npm run dev     # http://localhost:5173, proxies /api -> http://localhost:8000
npm run build   # -> dist/, served by the FastAPI app and deployed by the bundle
```
