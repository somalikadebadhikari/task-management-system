# AcadTrack: web front end

React + Vite + Tailwind. It talks to the FastAPI backend in `../backend`.

## Run it on your computer

1. Start the backend (in the `backend` folder):
   `.\venv\Scripts\python.exe -m uvicorn app.main:app --reload`
2. In a second terminal, in this `frontend` folder:
   ```
   npm install
   npm run dev
   ```
3. Open http://localhost:5173

The file `.env` tells the site where the backend is (`VITE_API_URL`). Change it if your backend runs elsewhere.
After changing `.env`, stop `npm run dev` (Ctrl + C) and start it again.

## What is where

| Folder / file | What it holds |
|---|---|
| `src/pages/` | One file per screen: Login, Dashboard, Tasks, TaskDetail, NewTask, Escalations |
| `src/components/` | Shared pieces: page layout, alert bell, badges, pagination |
| `src/api.js` | The one place that talks to the backend |
| `src/utils.js` | Product name, role names, status colours, date formatting |
| `src/index.css` | Colours and fonts (the design tokens) |

## Deploy to Netlify

The front end is a static site, so Netlify can host it. The backend and database must be hosted somewhere else.

1. Put the project on GitHub.
2. In Netlify: Add new site, Import an existing project, choose the repository.
3. Settings: Base directory `frontend`, Build command `npm run build`, Publish directory `dist`. (`netlify.toml` already holds these.)
4. Environment variables: `VITE_API_URL` = the address of the hosted backend (no trailing slash), and `VITE_SHOW_DEMO_LOGINS` = `false`.
5. On the backend host, set `CORS_ORIGINS` to the Netlify address, e.g. `https://your-site.netlify.app`.

`public/_redirects` makes page refreshes work (without it, refreshing /tasks gives a 404).
