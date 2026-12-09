# THE LOST & FOUND DETECTIVE (Part 1 + Part 2 + Part 3)

An AI-powered Lost & Found web application built for the **Prompt Wars Hackathon**, completing all three phases:
- **Part 1:** Modular React + Vite + Tailwind CSS frontend and FastAPI backend foundation.
- **Part 2:** Supabase PostgreSQL & Storage integration, CLIP image intelligence, SentenceTransformer (`all-MiniLM-L6-v2`) semantic matching, Haversine location & timestamp scoring, weighted matching engine, and grounded match explanations.
- **Part 3:** Multi-agent AI collaboration, confidential ownership verification, manual administrator oversight, multi-party notifications (with optional SMTP email delivery), and coordinated item recovery.

---

## Project Structure

```text
LOST-FOUND-DETECTIVE/
├── README.md
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── supabase/
│   │   └── migrations/
│   │       ├── 001_part2_schema.sql
│   │       └── 002_part3_workflow.sql
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── main.py
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   ├── coordinator_agent.py
│   │   │   ├── description_intelligence_agent.py
│   │   │   ├── image_intelligence_agent.py
│   │   │   ├── location_time_agent.py
│   │   │   ├── notification_agent.py
│   │   │   └── ownership_verification_agent.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── item.py
│   │   │   ├── matching.py
│   │   │   └── workflow.py
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── health.py
│   │   │   ├── items.py
│   │   │   ├── matching.py
│   │   │   ├── notifications.py
│   │   │   └── workflow.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── database_service.py
│   │       ├── image_embedding_service.py
│   │       ├── image_processing_service.py
│   │       ├── item_service.py
│   │       ├── location_matching_service.py
│   │       ├── matching_engine_service.py
│   │       ├── text_embedding_service.py
│   │       └── time_matching_service.py
│   └── tests/
│       ├── test_api.py
│       ├── test_part2_matching.py
│       └── test_part3_workflow.py
└── frontend/
    ├── .env
    ├── .env.example
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── index.css
        ├── main.jsx
        ├── components/
        │   ├── ApiStatusBadge.jsx
        │   ├── ItemCard.jsx
        │   ├── ItemDetailModal.jsx
        │   ├── ItemForm.jsx
        │   ├── Layout.jsx
        │   ├── MatchCard.jsx
        │   ├── Navbar.jsx
        │   ├── NotificationsBell.jsx
        │   └── StatCard.jsx
        ├── constants/
        │   └── categories.js
        ├── context/
        │   └── AuthContext.jsx
        ├── pages/
        │   ├── DashboardPage.jsx
        │   ├── LandingPage.jsx
        │   ├── LoginPage.jsx
        │   ├── MatchesPage.jsx
        │   ├── ProfilePage.jsx
        │   ├── RecoveryPage.jsx
        │   ├── RegisterPage.jsx
        │   ├── ReportFoundPage.jsx
        │   └── ReportLostPage.jsx
        └── services/
            └── api.js
```

---

## Database Setup (Supabase)

Run both SQL migrations sequentially in your Supabase SQL Editor:
1. `backend/supabase/migrations/001_part2_schema.sql` (`users`, `items`, `matches`, `notifications`, indexes, RLS, `item-images` bucket)
2. `backend/supabase/migrations/002_part3_workflow.sql` (`confidential_details` column on `items`, `verification_sessions` table, indexes, RLS)

Configure `backend/.env` from `backend/.env.example`. Keep `SUPABASE_SERVICE_ROLE_KEY` strictly in `backend/.env` (never in `frontend/.env`). If Supabase credentials are omitted, the backend transparently uses its in-memory fallback and local `uploads/` directory.

---

## Multi-Agent Workflow (Part 3)

1. **Coordinator Agent** (`coordinator_agent.py`) receives a Part 2 candidate match and orchestrates evidence collection.
2. **Image Intelligence Agent** (`image_intelligence_agent.py`) reuses Part 2 CLIP embeddings and visual analysis.
3. **Description Intelligence Agent** (`description_intelligence_agent.py`) reuses Part 2 SentenceTransformers (`all-MiniLM-L6-v2`) to inspect category, name, and semantic overlap.
4. **Location & Time Agent** (`location_time_agent.py`) reuses Part 2 Haversine distance and timestamp proximity services.
5. **Ownership Verification Agent** (`ownership_verification_agent.py`) generates category-aware questions, evaluates multiple claimant answers semantically against hidden `confidential_details`, flags inconsistencies, and recommends verification or manual admin review without ever revealing confidential answers or auto-authorizing handover.
6. **Notification Agent** (`notification_agent.py`) dispatches privacy-safe in-app alerts (and optional SMTP email when configured) to both lost and found reporters.

---

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service health, storage backend, AI models, and counts |
| `POST` | `/api/items/lost` | Report lost item with optional image & coordinates |
| `POST` | `/api/items/found` | Report found item with optional image, coordinates & private `confidential_details` |
| `GET` | `/api/items` | List reported items (private fields & confidential clues protected) |
| `GET` | `/api/items/{item_id}` | Fetch item details |
| `POST` | `/api/matching/find/{lost_item_id}` | Run multimodal matching against found items |
| `GET` | `/api/matching/results/{lost_item_id}` | Get matches for a lost item |
| `GET` | `/api/matching/all` | List all matches with optional category filter |
| `GET` | `/api/notifications` | List in-app notifications & unread count |
| `POST` | `/api/notifications/{id}/read` | Mark notification read |
| `POST` | `/api/workflow/start/{match_id}` | Coordinator Agent starts evidence collection & verification session |
| `GET` | `/api/workflow/sessions` | List verification & recovery sessions |
| `GET` | `/api/workflow/sessions/{session_id}` | Fetch session details (confidential clues excluded) |
| `POST` | `/api/workflow/sessions/{session_id}/verify` | Submit answers to Ownership Verification Agent |
| `POST` | `/api/workflow/sessions/{session_id}/review` | Record manual administrator review decision |
| `POST` | `/api/workflow/sessions/{session_id}/recover` | Coordinate recovery handover & mark items recovered |

---

## Commands to Run

**Backend (Terminal 1):**
```powershell
cd LOST-FOUND-DETECTIVE\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend (Terminal 2):**
```powershell
cd LOST-FOUND-DETECTIVE\frontend
npm install
npm run dev
```

**Tests:**
```powershell
cd LOST-FOUND-DETECTIVE\backend
.\.venv\Scripts\python.exe -m pytest -v
```
