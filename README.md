# Study Buddy AI

> An AI tutor that doesn't just answer your questions, but makes sure you understand them.

Study Buddy explains any topic in **Roman Urdu or English** with everyday desi examples, then closes the learning loop: it asks "did you understand?", re-explains in a different way if the answer is no, quizzes the student, finds weak topics and suggests revision.

| | |
|---|---|
| **Live demo (UI)** | https://studybuddy-ui-production-b6b96883.up.railway.app |
| **API docs (OpenAPI)** | `/docs` on the deployed FastAPI service |
| **Cloud platform** | Railway (Docker) |
| **Target users** | School, college and university students who study technical subjects in English but think in Urdu |

---

## Features

| Area | What it does |
|---|---|
| **AI tutor** | Ask about any topic in Roman Urdu or English at Beginner, Intermediate or Advanced level |
| **Teach Me Again** | Re-explain with a different method when the student does not understand |
| **Teacher personalities** | Friendly, Strict, Funny, Short & Simple |
| **Quiz system** | AI-generated MCQs, automatic scoring, explanations and parrot reactions |
| **Weak topics and revision** | Weak topics below 60%, strong topics from 80%, plus a revision plan |
| **Learning streak** | Current streak from saved chat and quiz activity |
| **Personalised tutor** | Weak topics and recent questions are added to the Gemini context |
| **Saved history** | Chats and quiz results are stored per verified Supabase user in MongoDB |
| **Vision** | Upload a screenshot, code image or diagram for explanation |
| **Voice** | Speech transcription and Edge TTS voice answers |
| **Study notes** | Generate structured notes and download a PDF |
| **Authentication** | Supabase signup and login with JWT bearer tokens |
| **Observability** | LangSmith traces chat and LLM calls |

The project is multimodal and combines text, vision, audio, PDF documents, an interactive UI, a documented API, Docker packaging and public cloud deployment.

---

## Architecture

```mermaid
flowchart TD
    U["Student Browser"] --> UI["Streamlit UI (ui/app.py)"]
    UI -->|"Signup / Login"| SA["Supabase Auth"]
    UI -->|"HTTP + Bearer token"| API["FastAPI Backend (api/main.py)"]
    API -->|"Verify token"| SA
    API -->|"Chat, quiz, notes, vision, audio"| G["Google Gemini via LangChain"]
    API -->|"Chats, quiz results, progress"| M[("MongoDB")]
    API -->|"Text to speech"| T["Edge TTS"]
    API -->|"PDF notes"| R["ReportLab"]
    API -.->|"Traces"| L["LangSmith"]
```

### The teaching loop

```mermaid
flowchart LR
    A["Explain"] --> B["Check: samajh aya?"]
    B -->|"No"| C["Teach Me Again (new method)"]
    C --> B
    B -->|"Yes"| D["Quiz"]
    D --> E["Score and explanations"]
    E --> F["Weak topics"]
    F --> G["Revision plan and streak"]
    G --> A
```

### CI/CD

```mermaid
flowchart LR
    D["Developer"] -->|"push / pull request"| GH["GitHub"]
    GH --> CI["GitHub Actions: pytest"]
    GH -->|"merge to main"| RW["Railway builds Docker images"]
    RW --> API["API service"]
    RW --> UI["UI service"]
```

### How a message flows

1. Streamlit sends the message, history, language, level, mode, personality and `reteach_round` to `POST /chat` with the student's bearer token.
2. FastAPI verifies the token with Supabase and validates the request with Pydantic.
3. A student context containing weak topics and recent questions is built from MongoDB.
4. `pipeline/prompts.py` builds the system prompt and Gemini is called through LangChain.
5. The reply is cleaned, saved to MongoDB and returned.
6. The UI shows the answer, follow-up questions, parrot reaction and optional spoken answer.

---

## Repository Structure

```text
api/
  auth.py       Supabase bearer-token verification
  main.py       FastAPI application and endpoints
pipeline/
  context.py    Student context and recent questions
  db.py         MongoDB operations with safe fallback
  notes.py      Study notes and PDF generation
  progress.py   Scores, weak topics, revision plan and streaks
  prompts.py    Tutor system prompts and personalities
  quiz.py       Quiz prompts and validated JSON parsing
  voice.py      Transcription and text-to-speech
ui/
  app.py        Streamlit interface
deployment/
  Dockerfile.api
  Dockerfile.ui
tests/          pytest suite
docs/           Project documentation
docker-compose.yml
```

---

## Technology Stack

| Area | Technology |
|---|---|
| UI | Streamlit |
| Backend | FastAPI, Pydantic, Uvicorn |
| AI | Google Gemini through LangChain |
| Voice output | Edge TTS |
| Authentication | Supabase signup, login and JWT |
| Database | MongoDB |
| PDF | ReportLab |
| Observability | LangSmith |
| Containers | Docker and Docker Compose |
| Hosting | Railway |
| Tests and CI | pytest and GitHub Actions |

---

## Setup

### Requirements

- Python 3.11 or newer
- Google Gemini API key
- Supabase project
- MongoDB Atlas or local MongoDB
- Docker Desktop, optional

### Environment Variables

Create `.env` in the repository root. Never commit it.

```env
GOOGLE_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-3.5-flash-lite

SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_supabase_anon_key

MONGODB_URI=mongodb+srv://user:password@cluster.mongodb.net/
MONGODB_DB=study_buddy

LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_langsmith_key
LANGSMITH_PROJECT=study-buddy-ai

TTS_VOICE_URDU=en-IN-NeerjaNeural
TTS_VOICE_EN=en-US-JennyNeural

API_URL=http://127.0.0.1:8000
```

### Run Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Terminal 1: API
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2: UI
$env:API_URL="http://127.0.0.1:8000"
streamlit run ui/app.py --server.port 8501
```

| Service | Address |
|---|---|
| UI | http://localhost:8501 |
| API | http://localhost:8000 |
| API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health |

### Run with Docker

```powershell
docker compose up --build
```

The API listens on port `8000` and the UI on `8501`. Use a MongoDB Atlas URI in `.env`; `localhost` inside a container refers to the container itself.

```powershell
docker compose down
```

---

## Deployment on Railway

The API and UI are deployed as two separate services from the same GitHub repository.

| | API service | UI service |
|---|---|---|
| Dockerfile | `deployment/Dockerfile.api` | `deployment/Dockerfile.ui` |
| Variables | `GOOGLE_API_KEY`, `GEMINI_MODEL`, `MONGODB_URI`, `MONGODB_DB`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `LANGSMITH_*` | `API_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY` |

- Generate a public domain for each service.
- Set the UI `API_URL` to the public HTTPS URL of the API service.
- Do not use `127.0.0.1` for `API_URL` in a Railway UI container.
- Add the UI URL to Supabase URL configuration.
- Allow the Railway application to access MongoDB through MongoDB Atlas network settings.
- Railway redeploys automatically when changes are pushed to `main`.

The live UI is available at:

https://studybuddy-ui-production-b6b96883.up.railway.app

---

## Authentication

1. The user signs up or logs in through Supabase.
2. Supabase returns an access token and refresh token.
3. The UI stores the session and refreshes it when needed.
4. Protected API requests send `Authorization: Bearer <access_token>`.
5. FastAPI verifies the token with Supabase and uses the verified user ID for MongoDB records.

Browser refresh restores the authentication cookie when it is valid. Signup requires the user to return to the login screen.

---

## API Reference

FastAPI exposes interactive OpenAPI documentation at `/docs` on the API service.

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/health` | No | API health |
| GET | `/db/health` | No | MongoDB connection |
| POST | `/chat` | Yes | Tutor chat |
| POST | `/chat/image` | Yes | Question from an image |
| GET | `/chat/sessions` | Yes | List saved sessions |
| GET | `/chat/session` | Yes | Messages for one session |
| GET | `/chat/history` | Yes | Latest saved session |
| POST | `/quiz/generate` | No | Generate a quiz |
| POST | `/quiz/result` | Yes | Save a quiz result |
| GET | `/quiz/history` | Yes | Quiz history |
| POST | `/voice/transcribe` | No | Speech to text |
| POST | `/voice/speak` | No | Text to speech |
| GET | `/progress/summary` | Yes | Score, weak topics, streak and revision plan |
| POST | `/notes/generate` | Yes | Study notes and PDF |

Example chat request:

```json
{
  "message": "Photosynthesis kya hoti hai?",
  "history": [],
  "language": "roman_urdu",
  "level": "Beginner",
  "mode": "samjhao",
  "personality": "friendly",
  "reteach_round": 0,
  "session_id": "session-id"
}
```

---

## Returning User History

MongoDB records use the verified Supabase user UUID, not only the email address or display name.

After login:

- Quiz history is loaded for that user.
- Progress, weak topics and streak are recalculated.
- Saved chat sessions appear in the sidebar.
- A selected session or latest session can be reopened.
- Chat and quiz selection state that exists only in Streamlit session memory is reset after an account change.

---

## Parrot Quiz Reactions

Correct answers trigger the happy mood and happy voice. Wrong answers trigger the sad mood and sad voice.

Every sound event has a unique sequence number, so repeated correct or wrong answers should replay rather than reuse a cached audio state. Browser refresh does not replay an old reaction; it starts a new session and only new answers trigger audio.

---

## Testing and CI

```powershell
pytest
```

The tests cover authentication, database, sessions, quiz, progress, streak, vision and voice behavior. GitHub Actions runs pytest on every push and pull request.

---

## Development Workflow

Changes are developed on Git branches and merged into `main` through pull requests or direct pushes. Commit history should use focused prefixes such as `feat:`, `fix:`, `test:`, `docs:` and `chore:`.

---

## Limitations and Future Work

- Expose selected FastAPI functions through an MCP server and tool-selecting agent.
- Stream Gemini responses instead of returning the complete answer.
- Add a LangSmith evaluation set and thumbs-up/down feedback.
- Add a complete English UI.
- Protect `/quiz/generate` and voice endpoints with authentication.
- Add leaderboards, daily challenges and Study Battle mode.
