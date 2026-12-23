# Frontend

React and TypeScript web interface, built with Vite, Tailwind CSS, shadcn/ui and Recharts.

## Local development

Requires Node.js 22.12 or newer. The backend must be running; see its [README](../backend/README.md).

```bash
npm ci
npm run dev
```

The app looks for the backend at http://localhost:8000. To change that, copy `.env.example` to `.env`.

`node_modules` contains files built for one operating system. Run `npm ci` again after switching between
Windows and Linux.

## Commands

| Command | Purpose |
|---------|---------|
| `npm run dev` | Start the development server |
| `npm run build` | Check types and build for production |
| `npm test` | Run the unit tests |
| `npm run lint` | Check code style |

## Layout

| Path | Purpose |
|------|---------|
| `src/pages/` | Landing page and analysis page |
| `src/components/data/` | Sections of the analysis page |
| `src/components/ui/` | shadcn/ui components |
| `src/hooks/useAnalysis.ts` | Sends signals to the API one at a time and tracks progress |
| `src/lib/tce.ts` | Reads the CSV, matches FITS files to stars and applies thresholds |
| `src/lib/api.ts` | API client |
