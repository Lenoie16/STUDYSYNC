# StudySync — Real-Time Collaborative Study Platform
- Ask doubts using `?your question`
- AI-generated responses
- Fast assistance for learning sessions

### ⏳ Pomodoro Productivity Timer
- Shared room-wide Pomodoro timer
- Productivity-focused collaborative studying
- Synchronized timer events

### 📄 Session Summaries
- Automatic session summarization
- Export/download summaries
- Doubt tracking and AI response history

---

## 🛠️ Tech Stack

### Backend
- Django 5
- Django Channels
- Daphne ASGI Server

### Real-Time Communication
- WebSockets
- Channels Layer

### Frontend
- HTML5
- CSS3
- JavaScript

### AI Integration
- OpenAI API

### Utilities
- WhiteNoise
- PyPDF
- Requests

---

## 📂 Project Structure

```bash
studysync/
│
├── accounts/              # Authentication & user management
├── rooms/                 # Study room logic
│   ├── services/          # AI and utility services
│   ├── consumers.py       # WebSocket consumers
│   ├── models.py
│   ├── views.py
│   └── routing.py
│
├── static/                # Static assets
├── templates/             # HTML templates
├── studysync/             # Project configuration
│   ├── settings.py
│   ├── asgi.py
│   └── urls.py
│
├── manage.py
├── requirements.txt
└── README.md---

## Quickstart (Windows)

1) Create + activate a venv

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2) Install deps

```powershell
pip install -r requirements.txt
```

3) Migrate + create admin

```powershell
python manage.py migrate
python manage.py createsuperuser
```

4) Run (ASGI via Daphne)

```powershell
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## AI setup (optional)

Set an API key and (optionally) a model:

```powershell
$env:OPENAI_API_KEY="..."
$env:OPENAI_MODEL="gpt-4.1-mini"
```

If `OPENAI_API_KEY` is not set, the app will return a friendly placeholder response.

