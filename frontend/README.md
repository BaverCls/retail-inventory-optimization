# CENG-1 frontend

React + Vite + TypeScript with React Router. This is a structural placeholder;
the final visual design will be supplied separately through Google Stitch.
The selected Vite 7 toolchain requires Node 20.19+ on the 20.x line or 22.12+.
This workstation's Node 22.17.0 meets that requirement.

From `frontend/` (PowerShell):

```powershell
npm.cmd ci
npm.cmd run dev
```

Open `http://127.0.0.1:5173`. Use `npm` instead of `npm.cmd` outside Windows.
`npm.cmd` avoids PowerShell's `npm.ps1` execution-policy restriction.

```powershell
npm.cmd run typecheck
npm.cmd run build
npm.cmd run preview
```

`build` includes TypeScript validation. Preview serves the production bundle at
`http://127.0.0.1:4173`; it is local verification tooling, not a deployment.
Commit `package-lock.json` with future source changes for reproducible installs;
this bootstrap does not create any Git commit.

| Route | Page |
| --- | --- |
| `/` | Overview |
| `/products` | Products / Inventory |
| `/forecast` | Forecast |
| `/planning` | Assortment & Replenishment |
| `/ai-analyst` | AI Analyst |

`App.tsx` owns routing; `components/AppShell.tsx` owns shared navigation/layout;
`pages/` contains replaceable presentation; `src/api/` contains HTTP access.
Overview checks the real process health endpoint through a separate component
and API client. No sample business data or analytical behavior is fabricated.

Start FastAPI on `127.0.0.1:8000` in another terminal for the health indicator.
Vite proxies `/api/health` to `/health` in both development and local preview.
If the backend is stopped, the page displays an unavailable message.

Later workflow: Stitch designs -> replace page presentation and styling ->
retain routing/shell/data-access boundaries -> integrate confirmed APIs.
No scenario planner UI is implemented. `/scenarios` and main dashboard integration
remain pending agreement with CENG-2; unknown routes use the not-found page.
