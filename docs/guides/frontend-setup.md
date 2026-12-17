# Frontend Setup

The application uses React, TypeScript, Vite and npm.

## Install dependencies

From the repository root:

```powershell
cd frontend
npm ci
```

## Start development server

Ensure FastAPI is running on port 8000.

```powershell
npm run dev
```

Open http://127.0.0.1:5173.

The Vite development proxy forwards API and health
requests to the backend.

## Build and validate

```powershell
npm run build
npm run lint
```

Both commands completed successfully during project
validation.

The development proxy is not a production deployment
configuration. The application remains local-only.