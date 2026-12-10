# Study Buddy Project Documentation

Study Buddy is a full-stack AI learning assistant for students. It provides explanations, quizzes, progress tracking, revision plans, saved chat history, image understanding, voice interaction, and PDF study notes.

## Live Application

https://studybuddy-ui-production-b6b96883.up.railway.app

## Project Objective

The project aims to provide personalized learning in Roman Urdu and English. Students can select their level and teacher personality, ask questions, take quizzes, review weak topics, and continue previous chat sessions.

## Main Features

- AI tutor chat
- Beginner, intermediate, and advanced levels
- Roman Urdu and English responses
- Friendly, strict, and motivational teaching styles
- Quiz generation and answer checking
- Weak-topic and revision planning
- Learning streak and overall score
- Saved chat history and sessions
- Supabase signup and login
- MongoDB progress storage
- Image understanding
- Audio transcription and text-to-speech
- PDF notes generation

## Technology Stack

| Area | Technology | Purpose |
|---|---|---|
| Frontend | Streamlit | Interactive web interface |
| Backend | FastAPI | REST API and request validation |
| AI | Google Gemini and LangChain | Chat, quizzes, notes, audio, and vision |
| Authentication | Supabase | Signup, login, JWT, and session refresh |
| Database | MongoDB | Chat, quiz, and progress records |
| Voice | Edge TTS | Text-to-speech |
| PDF | ReportLab | PDF study-note generation |
| Containers | Docker and Docker Compose | Local application deployment |
| Hosting | Railway | Public UI and API deployment |
| Testing | pytest | Automated test suite |
| CI | GitHub Actions | Tests after push and pull request |

## Repository Structure

```text
api/
  auth.py       Supabase bearer-token verification
  main.py       FastAPI application and endpoints

pipeline/
  context.py    Student context and recent questions
  db.py         MongoDB operations
  notes.py      PDF and study-note processing
  progress.py   Scores, weak topics, revision, and streaks
  prompts.py    Gemini system prompts
  quiz.py       Quiz generation and parsing
  voice.py      Transcription and text-to-speech

ui/
  app.py        Streamlit interface

deployment/
  Dockerfile.api
  Dockerfile.ui

tests/          pytest test suite
docs/           Project documentation
```

## System Architecture

```text
Student Browser
      |
      v
Streamlit UI
      |
      +---- Supabase Auth API ----> Login and JWT
      |
      v
FastAPI Backend
      |
      +---- Supabase Auth API ----> Verify bearer token
      +---- Google Gemini ----------> AI responses
      +---- MongoDB ----------------> Save and retrieve data
      +---- Edge TTS ---------------> Generate speech
      +---- ReportLab -------------> Generate PDF notes
```

### Frontend

`ui/app.py` provides the authentication form, chat interface, quiz UI, progress sidebar, saved sessions, image upload, voice controls, theme, and language settings.

The frontend sends HTTP requests to FastAPI using the `API_URL` environment variable.

### Backend

`api/main.py` validates Pydantic request models and exposes endpoints for chat, image chat, quizzes, voice, progress, sessions, and notes.

### AI Layer

Google Gemini is called through LangChain. The system prompt contains:

- Selected language
- Student level
- Teaching mode
- Teacher personality
- Weak-topic and recent-question context

### Database

MongoDB collections include `chats` and `quiz_results`. Chat and quiz records use the verified Supabase user ID, not an attacker-selected name or user ID.

If MongoDB is unavailable, database operations return empty results or `False`; the application can still start.

## Authentication and JWT Flow

### Login

1. User enters email and password in Streamlit.
2. Streamlit sends the credentials to Supabase.
3. Supabase verifies them and returns an access token and refresh token.
4. Streamlit stores the user ID, email, tokens, and expiry.
5. Protected API requests include the access token as a bearer token.
6. FastAPI calls Supabase `/auth/v1/user` to verify the token.
7. FastAPI uses the verified Supabase user ID to retrieve or store MongoDB records.

### Signup

The signup form collects name, email, and password. The name is stored in Supabase user metadata as `full_name`.

After signup:

- The UI stays on the login screen.
- Email verification is required if enabled in Supabase.
- The user must enter the credentials again to login.

### Bearer Header

Protected endpoints require:

```http
Authorization: Bearer <access_token>
```

### Session Persistence

The UI stores session data in an authentication cookie. A normal browser refresh can restore the account. Supabase refresh tokens renew expired access tokens. Invalid or expired sessions clear the login state and show the login screen.

### Environment Variables

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_supabase_anon_key
```

## MongoDB Data and Returning Users

MongoDB records do not store the display name as the main identity. They store the Supabase user UUID in `user_id`.

When a user logs in again:

- MongoDB quiz history is fetched using the same Supabase user ID.
- Overall progress and weak topics are recalculated.
- Learning streak is recalculated from stored activity.
- Saved chat sessions are listed in the sidebar.
- The latest or selected saved chat can be loaded again.
- UI-only quiz selections and unsaved local state are reset.

If MongoDB was unavailable during a previous chat or quiz, that data cannot be recovered. MongoDB connection and Railway environment variables must therefore be configured correctly.

## API Reference

FastAPI documentation is available at `/docs`.

### Health

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| GET | `/health` | No | API health |
| GET | `/db/health` | No | MongoDB connection |

### Chat

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| POST | `/chat` | Yes | Text chat |
| POST | `/chat/image` | Yes | Image question |
| GET | `/chat/sessions` | Yes | Saved chat session list |
| GET | `/chat/session?session_id=...` | Yes | Messages in one session |
| GET | `/chat/history` | Yes | Latest saved session |

Example text chat request:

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

### Quiz

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| POST | `/quiz/generate` | No | Generate a quiz |
| POST | `/quiz/result` | Yes | Save quiz result |
| GET | `/quiz/history` | Yes | Get quiz history |

### Voice

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| POST | `/voice/transcribe` | No | Convert base64 audio to text |
| POST | `/voice/speak` | No | Convert text to base64 MP3 |

### Progress and Notes

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| GET | `/progress/summary` | Yes | Overall progress, weak topics, streak, and revision plan |
| POST | `/notes/generate` | Yes | Generate notes and PDF |

## Parrot Quiz Voice

The parrot reacts to each quiz answer:

- Correct answer: happy mood and happy voice
- Wrong answer: sad mood and sad voice
- Final quiz result: happy or sad according to the overall score

Every sound event receives a unique sequence number. This makes repeated correct or wrong answers trigger playback instead of relying on the same audio state.

Browser refresh does not repeat a previous quiz sound. It restores the session account, but only new answer events should play a new parrot sound.

## Local Setup

Requirements:

- Python 3.11 or newer
- Google Gemini API key
- Supabase project
- MongoDB instance
- Docker Desktop for containers
- Railway account for production deployment

Create `.env`:

```env
GOOGLE_API_KEY=your_google_api_key
GEMINI_MODEL=gemini-3.5-flash-lite

SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_supabase_anon_key

MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=study_buddy

TTS_VOICE_URDU=en-IN-NeerjaNeural
TTS_VOICE_EN=en-US-JennyNeural

API_URL=http://127.0.0.1:8000
```

Install and start locally:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Start FastAPI:

```powershell
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

Start Streamlit in another terminal:

```powershell
$env:API_URL="http://127.0.0.1:8000"
streamlit run ui/app.py --server.port 8501
```

Local URLs:

- UI: `http://localhost:8501`
- API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- API health: `http://localhost:8000/health`

## Docker Setup

```powershell
docker compose up --build
```

Docker starts:

- API container on port `8000`
- UI container on port `8501`

Stop containers:

```powershell
docker compose down
```

## Railway Deployment

Deploy API and UI as separate Railway services.

Configure the API service with:

- `GOOGLE_API_KEY`
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `MONGODB_URI`
- `MONGODB_DB`
- `GEMINI_MODEL`

Configure the UI service with:

- `API_URL` set to the public or Railway-private API URL
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`

Do not use `http://127.0.0.1:8000` as `API_URL` in the Railway UI container. Railway browser traffic uses the UI service's public HTTPS URL, and the UI connects to a separate API service URL.

## Testing

Run the test suite:

```powershell
pytest
```

GitHub Actions runs pytest for pushes and pull requests.

## Presentation Summary

Study Buddy is a full-stack AI learning platform built with Streamlit and FastAPI. Google Gemini provides explanations and quizzes, Supabase provides secure login and JWT bearer authentication, and MongoDB stores student chat and quiz data. Docker Compose supports local deployment, and Railway provides public production URLs.

## Presentation Flow

1. Open the deployed Streamlit URL.
2. Create or log into a Supabase account.
3. Select language, level, and personality.
4. Ask a question in chat mode.
5. Generate a quiz.
6. Answer correct and wrong questions to demonstrate parrot reactions.
7. Submit the quiz and show saved progress.
8. Open an old chat session or weak-topic revision.
9. Open FastAPI `/docs` to demonstrate endpoints.
10. Explain authentication, MongoDB, Docker, and Railway.

## MCP and Assistant Tools

MCP is not a runtime component of this project. Development tools such as file editing, PowerShell, Pylance, web inspection, and GitHub integration were used during implementation and verification.

The application runtime uses Streamlit, FastAPI, Supabase, MongoDB, Google Gemini, Docker, and Railway. MCP was not added as an application dependency or service.
