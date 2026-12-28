# BorrowBuddy frontend

React + Vite user interface for BorrowBuddy.

## Run locally
1. Install Node.js 18 or newer.
2. From this directory run `npm install`.
3. Copy `.env.example` to `.env` and set `VITE_API_URL` to the Flask API base URL.
4. Run `npm run dev` and open the local URL printed by Vite.
5. Run `npm test` to execute the data-shape unit tests.
6. Run `npm run build` to verify the production build.

## API contract expected
- `POST /auth/register` — { name, email, password }, returns { token } or { access_token }.
- `POST /auth/login` — { email, password }, returns { token } or { access_token }.
- `GET /items?search=` — returns an array of items or { items: [] }.
- `GET /users/me/dashboard` — returns user/profile, listings/items, and requests data.

The frontend does not insert sample listings. If the API is unavailable, it displays an error/empty state instead. Coordinate any route or response-shape changes with the backend owner before integration.
