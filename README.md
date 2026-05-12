# CareVault

CareVault is an AI-powered family health record manager built feature-by-feature with:

- Frontend: React + Bootstrap
- Backend: Flask REST API
- Database: MySQL
- OCR: pytesseract + OpenCV
- Data logging: pandas (Excel)

## Features Included

### Feature 1: Authentication Foundation

This module sets up the production-ready project foundation and secure authentication flow:

- User registration
- User login
- JWT-protected session lookup
- React auth screens
- Bootstrap UI shell
- MySQL schema for users

### Feature 2: Family Member Management

This module adds secure member ownership and CRUD management:

- Add family member
- List all family members for the logged-in user
- Update member details
- Delete member details
- React members page with add/edit/delete actions
- Shared post-login navigation

## File Structure

```text
CareVault/
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |   |-- auth_routes.py
|   |   |   |-- health_routes.py
|   |   |   `-- member_routes.py
|   |   |-- config/
|   |   |   `-- settings.py
|   |   |-- db/
|   |   |   `-- mysql.py
|   |   |-- middleware/
|   |   |   `-- auth_guard.py
|   |   |-- models/
|   |   |   |-- family_member_model.py
|   |   |   `-- user_model.py
|   |   |-- schemas/
|   |   |   |-- auth.py
|   |   |   `-- family_member.py
|   |   |-- services/
|   |   |   |-- auth_service.py
|   |   |   `-- family_member_service.py
|   |   |-- utils/
|   |   |   |-- errors.py
|   |   |   |-- response.py
|   |   |   `-- security.py
|   |   `-- __init__.py
|   |-- instance/
|   |   `-- schema.sql
|   |-- .env.example
|   |-- requirements.txt
|   `-- run.py
|-- frontend/
|   |-- src/
|   |   |-- api/
|   |   |   `-- client.js
|   |   |-- components/
|   |   |   |-- AppNavbar.jsx
|   |   |   `-- ProtectedRoute.jsx
|   |   |-- context/
|   |   |   `-- AuthContext.jsx
|   |   |-- layouts/
|   |   |   |-- AuthLayout.jsx
|   |   |   `-- ProtectedLayout.jsx
|   |   |-- pages/
|   |   |   |-- DashboardPage.jsx
|   |   |   |-- LoginPage.jsx
|   |   |   |-- MembersPage.jsx
|   |   |   `-- RegisterPage.jsx
|   |   |-- styles/
|   |   |   `-- app.css
|   |   |-- App.jsx
|   |   `-- main.jsx
|   |-- index.html
|   |-- package.json
|   `-- vite.config.js
|-- .gitignore
`-- README.md
```

## Setup Instructions

### 1. Backend setup

Create the MySQL database:

```sql
CREATE DATABASE carevault;
```

Run the schema from [schema.sql](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\instance\schema.sql).
If Feature 1 was already set up earlier, rerun the same schema file so the `family_members` table is created.

Install backend dependencies:

```powershell
cd C:\Users\LENOVO\OneDrive\Desktop\Project\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and update the database credentials.

Run the backend:

```powershell
python run.py
```

Backend runs on `http://localhost:5000`.

### 2. Frontend setup

Install frontend dependencies:

```powershell
cd C:\Users\LENOVO\OneDrive\Desktop\Project\frontend
npm install
```

Run the frontend:

```powershell
npm run dev
```

Frontend runs on `http://localhost:5173`.

## How To Test

1. Open the register page.
2. Create a new account with a strong password.
3. Sign in with the same account.
4. Confirm you are redirected to the dashboard.
5. Open the `Members` page from the navigation bar.
6. Add a family member and confirm the profile appears in the list.
7. Edit that member and confirm the updated values are shown.
8. Delete that member and confirm it is removed from the list.
9. Refresh the page and confirm protected routes still work using the JWT token.
10. Click logout and confirm protected routes are blocked again.

## Where Each File Belongs

- [backend/run.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\run.py): Backend entry point for local development.
- [backend/app/__init__.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\__init__.py): Flask app factory and extension wiring.
- [backend/app/config/settings.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\config\settings.py): Environment-based configuration.
- [backend/app/db/mysql.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\db\mysql.py): Reusable MySQL connection helpers.
- [backend/app/api/auth_routes.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\api\auth_routes.py): Authentication REST endpoints.
- [backend/app/api/health_routes.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\api\health_routes.py): Health endpoint for environment checks.
- [backend/app/api/member_routes.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\api\member_routes.py): Family member CRUD endpoints.
- [backend/app/middleware/auth_guard.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\middleware\auth_guard.py): JWT request protection helper.
- [backend/app/models/family_member_model.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\models\family_member_model.py): Database operations for owned family member records.
- [backend/app/models/user_model.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\models\user_model.py): Database operations for user records.
- [backend/app/schemas/auth.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\schemas\auth.py): Input validation for auth payloads.
- [backend/app/schemas/family_member.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\schemas\family_member.py): Validation for family member payloads.
- [backend/app/services/auth_service.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\services\auth_service.py): Business logic for registration/login/session lookup.
- [backend/app/services/family_member_service.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\services\family_member_service.py): Business logic for family member ownership and CRUD.
- [backend/app/utils/errors.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\utils\errors.py): Reusable application error class with status codes.
- [backend/app/utils/security.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\utils\security.py): Password hashing and JWT helpers.
- [backend/app/utils/response.py](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\app\utils\response.py): Consistent API response helpers.
- [backend/instance/schema.sql](C:\Users\LENOVO\OneDrive\Desktop\Project\backend\instance\schema.sql): MySQL tables for authentication and family members.
- [frontend/package.json](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\package.json): Frontend dependencies and scripts.
- [frontend/vite.config.js](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\vite.config.js): Vite configuration and backend proxy.
- [frontend/src/main.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\main.jsx): React bootstrap entry file.
- [frontend/src/App.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\App.jsx): Route composition for the app.
- [frontend/src/api/client.js](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\api\client.js): Shared Axios client.
- [frontend/src/components/AppNavbar.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\components\AppNavbar.jsx): Shared logged-in navigation.
- [frontend/src/context/AuthContext.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\context\AuthContext.jsx): Session state and auth actions.
- [frontend/src/layouts/AuthLayout.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\layouts\AuthLayout.jsx): Shared Bootstrap auth page layout.
- [frontend/src/layouts/ProtectedLayout.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\layouts\ProtectedLayout.jsx): Shared layout for authenticated screens.
- [frontend/src/components/ProtectedRoute.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\components\ProtectedRoute.jsx): Route guard for authenticated screens.
- [frontend/src/pages/RegisterPage.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\pages\RegisterPage.jsx): Registration UI.
- [frontend/src/pages/LoginPage.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\pages\LoginPage.jsx): Login UI.
- [frontend/src/pages/DashboardPage.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\pages\DashboardPage.jsx): Protected starter dashboard.
- [frontend/src/pages/MembersPage.jsx](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\pages\MembersPage.jsx): Add, edit, list, and delete family members.
- [frontend/src/styles/app.css](C:\Users\LENOVO\OneDrive\Desktop\Project\frontend\src\styles\app.css): Global styling for the first module.
