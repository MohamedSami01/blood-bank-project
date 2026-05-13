# Architecture Overview

This document explains the intended architecture for the Gym Management System scaffold.

- Backend: Node.js + Express, modular structure (controllers, routes, services, middleware, models, config).
- Auth: JWT with roles `admin` and `trainer`.
- Database: MongoDB (Mongoose). Designed to run on MongoDB Atlas or local Docker-compose mongodb.
- Frontend: Vite + React, Context API for global state and Axios for API calls.
- Integrations: QR generation via `qrcode`, PDF generation via `pdfkit` (or WeasyPrint alternative via a microservice), backup script writes local JSON snapshots.

Notes and next steps:
- Implement RBAC middleware in `backend/src/middleware/auth.js` that checks JWT role claim.
- Add `services/pdf_service.js` to centralize PDF/receipt/report generation.
- Implement offline sync logic and localIndexedDB usage in frontend for offline support.
