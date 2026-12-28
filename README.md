# BorrowBuddy

BorrowBuddy is a peer-to-peer borrowing platform for classmates, friends, and neighbours to lend and borrow useful items such as books, calculators, tools, and sports equipment.

## Technology and architecture
- Application: Python Flask
- Frontend: HTML, Jinja templates, CSS
- Database: SQLite
- Rendering: Server-rendered pages through normal Flask routes

**No API architecture:** this project does not use REST APIs, JSON API endpoints, fetch, Axios, or separate frontend-to-backend API calls. Forms submit to normal Flask routes; Flask validates requests, updates SQLite, and renders HTML.

## Implemented workflows
- Registration, login, logout, password hashing, and session authentication
- CSRF protection for form submissions
- Create, edit, and delete personal item listings
- Browse, search, and category-filter available listings
- Submit borrow requests; owners can accept or reject
- Mark accepted items as returned
- Dashboard for personal listings and related borrow requests
- Ownership/authorization checks and friendly error pages

## Run locally
1. Install Python 3.10 or newer.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`.
4. Set a strong `SECRET_KEY` environment variable before deployment.
5. Start the app: `python run.py`.
6. Open `http://127.0.0.1:5000`.

SQLite database is created automatically under the Flask instance folder. Set `BORROWBUDDY_DATABASE` to choose another database path.

## Run tests
`python -m unittest discover -s tests -v`

## Team task allocation
- **Priyadharshini:** Server-rendered frontend and page templates — [PRIYADHARSHINI_TASKS.txt](PRIYADHARSHINI_TASKS.txt)
- **Dhivya:** Item management and borrowing workflow — [DHIVYA_TASKS.txt](DHIVYA_TASKS.txt)
- **Ashwini:** Flask backend, database, and authentication — [ASHWINI_TASKS.txt](ASHWINI_TASKS.txt)

The integrated baseline now includes all three workflow areas. Coordinate subsequent feature ownership and review changes through separate branches and pull requests. Avoid editing another member's feature files without agreement.

## Contribution requirement
The team requirement is at least 30 meaningful commits and 30 meaningful pull requests project-wide. These are real contribution targets, not artificial activity. Each PR should contain a genuine feature, fix, test, or documentation change and be reviewed before merging.
