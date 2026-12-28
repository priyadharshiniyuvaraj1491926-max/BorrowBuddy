# BorrowBuddy

BorrowBuddy is a peer-to-peer borrowing platform for classmates, friends, and neighbours to lend and borrow useful items such as books, calculators, tools, and sports equipment.

## Technology and architecture
- Application: Python Flask
- Frontend: HTML, Jinja templates, CSS, and JavaScript
- Database: SQLite
- Rendering: Server-rendered pages through normal Flask routes

**Important: This project must not use REST APIs or JSON API endpoints.** Do not use fetch, Axios, or separate frontend-to-backend API calls. HTML forms submit to normal Flask routes; Flask handles the request, reads/writes SQLite, and renders the next HTML page.

## Core features
- User registration, login, and logout
- Add, edit, and remove item listings
- Browse and search available items
- Send borrow requests
- Accept or reject incoming requests
- Track borrowed, returned, and overdue items
- User dashboard

## Team task allocation
- **Priyadharshini:** Frontend and server-rendered UI — [PRIYADHARSHINI_TASKS.txt](PRIYADHARSHINI_TASKS.txt)
- **Dhivya:** Item management and borrowing workflow — [DHIVYA_TASKS.txt](DHIVYA_TASKS.txt)
- **Ashwini:** Flask backend, database, and authentication — [ASHWINI_TASKS.txt](ASHWINI_TASKS.txt)

## Collaboration workflow
Each member should work on a separate feature branch, commit focused changes, and open a pull request for review. Agree on Flask route names, shared template conventions, and folder boundaries before integration. Do not introduce API contracts.

## Project status
The team task allocation and no-API architecture are documented. Existing frontend implementation must be checked and aligned with this architecture before claiming end-to-end integration.

## Contribution requirement
The team must complete at least 30 meaningful Git commits and 30 meaningful pull requests project-wide. These are project-wide minimum targets, not empty or duplicate activity. Every commit must contain a genuine, relevant change; every pull request must contain a meaningful feature, fix, test, or documentation contribution and be reviewed before merging.
