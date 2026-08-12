# How to Run Hemara Financial Intelligence Application

## 🏗️ Architecture Overview

Hemara is a **two-tier application**:
1. **Backend**: FastAPI + LangGraph multi-agent system (Python)
2. **Frontend**: Flutter web app (Dart)

Both must run simultaneously for full functionality.

---

## 📋 Prerequisites

### Required Software
- ✅ **Python 3.10+** (Installed: 3.10.11)
- ✅ **Flutter SDK 3.12+** (Installed: 3.44.9)
- ✅ **Chrome browser** (for web frontend)

### Optional
- PostgreSQL (or use SQLite with `USE_SQLITE=1`)
- Redis (for NAV data caching)
- Anthropic API key (or run in offline mode)

---

## 🚀 Quick Start (Both Servers Running)

**Good news**: Both servers are **already running**!

### Backend
- **URL**: http://127.0.0.1:8731
- **Status**: ✅ Running
- **Process ID**: Terminal 2

### Frontend  
- **URL**: http://localhost:8080
- **Status**: ✅ Running in Chrome
- **Process ID**: Terminal 3

### Access the App
Simply open Chrome and navigate to: **http://localhost:8080**

---

## 🔄 How to Start/Stop Servers

### Option 1: Quick Commands (Recommended)

#### Start Both Servers (if not running)
```powershell
# Terminal 1 - Backend
cd C:\Users\Admin\Desktop\hemara-backend\Hemara
uvicorn api:app --host 127.0.0.1 --port 8731 --reload

# Terminal 2 - Frontend (separate window)
cd C:\Users\Admin\Desktop\hemara-backend\hemarafrontend
flutter run -d chrome --web-port=8080
```

#### Stop Servers
- Press **Ctrl+C** in each terminal window

### Option 2: Using Scripts

#### Backend Start Script (Already exists)
```powershell
cd C:\Users\Admin\Desktop\hemara-backend\Hemara
.\run_backend.ps1
```

#### Frontend Start Script (Create if needed)
```powershell
# Save as: hemarafrontend\run_frontend.ps1
cd $PSScriptRoot
flutter run -d chrome --web-port=8080
```

---

## 📁 Project Structure

```
hemara-backend/
├── Hemara/                    # Backend (Python/FastAPI)
│   ├── api.py                 # Main API entry point ⭐
│   ├── hemara/
│   │   ├── agents/           # Multi-agent system
│   │   │   ├── orchestrator.py   # Intent classification
│   │   │   ├── budget_sip.py     # SIP budget calculator
│   │   │   ├── mutual_fund.py    # Fund comparison
│   │   │   ├── insurance.py      # Coverage gap analyzer
│   │   │   ├── anomaly_watch.py  # Expense anomaly detection
│   │   │   ├── reconciliation.py # Budget reconciliation
│   │   │   └── guardrail.py      # Safety checks
│   │   ├── api/              # Old API (not used by Flutter)
│   │   ├── compliance/       # Audit, consent, minimizer
│   │   ├── data/             # MFapi client, mock data
│   │   ├── db.py             # Database layer ⭐
│   │   ├── graph.py          # LangGraph setup ⭐
│   │   ├── llm.py            # Anthropic LLM client
│   │   ├── state.py          # State definitions
│   │   ├── config.py         # Configuration
│   │   └── logging_setup.py  # Logging
│   ├── tests/                # 104 test files
│   ├── data/                 # SQLite database
│   │   └── hemara.db         # Local database file
│   ├── logs/                 # Application logs
│   ├── .env                  # Environment config ⭐
│   ├── requirements.txt      # Python dependencies
│   └── pyproject.toml        # Project metadata
│
└── hemarafrontend/           # Frontend (Flutter/Dart)
    ├── lib/
    │   ├── main.dart         # App entry point ⭐
    │   ├── models/           # Data models (4 files)
    │   ├── providers/        # State management (4 files)
    │   ├── services/         # API client ⭐
    │   │   └── hemara_api_service.dart
    │   ├── theme/            # Colors, typography (3 files)
    │   ├── views/            # UI screens (11 files)
    │   └── widgets/          # Reusable components (12 files)
    ├── build/web/            # Compiled web app
    ├── pubspec.yaml          # Flutter dependencies ⭐
    └── analysis_options.yaml # Linter config
```

---

## ⚙️ Configuration

### Backend Configuration (.env)

Located at: `Hemara/.env`

```bash
# Database - Use SQLite for local development
USE_SQLITE=1

# Optional: PostgreSQL (only if USE_SQLITE=0)
DATABASE_URL=postgresql://hemara:hemara@localhost:5432/hemara

# Optional: Redis for caching
REDIS_URL=redis://localhost:6379/0

# Optional: LLM Configuration (works in offline mode without key)
ANTHROPIC_API_KEY=              # Leave empty for offline/deterministic mode
HEMARA_LLM_MODEL=claude-opus-5  # Model name

# CORS - Allow frontend origin
FRONTEND_ORIGIN=http://localhost:*

# Optional: MFapi.in for real mutual fund data
MFAPI_BASE_URL=https://api.mfapi.in/mf
```

**Important Settings**:
- `USE_SQLITE=1` - No Docker/Postgres needed (recommended for dev)
- `ANTHROPIC_API_KEY` - Can be empty (runs in deterministic mode)
- `FRONTEND_ORIGIN=http://localhost:*` - Allows any localhost port

### Frontend Configuration

**Base URL** is auto-detected:
- Web: `http://localhost:8731`
- Android emulator: `http://10.0.2.2:8731`
- Override: `flutter run --dart-define=API_BASE_URL=http://your-backend:8731`

No `.env` file needed for frontend!

---

## 🔧 Development Workflow

### First Time Setup

#### Backend Setup
```powershell
# 1. Navigate to backend
cd C:\Users\Admin\Desktop\hemara-backend\Hemara

# 2. Create/activate virtual environment (optional but recommended)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies (already done, but for reference)
pip install -r requirements.txt

# 4. Verify .env configuration
# Make sure USE_SQLITE=1 is set

# 5. Run tests to verify everything works
python -m pytest -v
# Expected: 104 passed

# 6. Start backend
uvicorn api:app --host 127.0.0.1 --port 8731 --reload
```

#### Frontend Setup
```powershell
# 1. Navigate to frontend
cd C:\Users\Admin\Desktop\hemara-backend\hemarafrontend

# 2. Get dependencies (already done, but for reference)
flutter pub get

# 3. Verify code (optional)
flutter analyze

# 4. Start frontend
flutter run -d chrome --web-port=8080
```

---

## 🎯 Using the Application

### Step-by-Step User Flow

1. **Open Browser**: http://localhost:8080

2. **Splash Screen** (auto-advances)
   - Welcome message
   - Loads ~2 seconds

3. **Login/Signup Screen**
   - Click "Sign Up"
   - Enter your name
   - Click "Create Account"

4. **Consent Screen**
   - Read disclosure notice
   - Click "I Accept"

5. **Profile Setup**
   - Monthly Income: e.g., 70000
   - Age: e.g., 29
   - Dependents: e.g., 1
   - Risk Appetite: Select (conservative/moderate/aggressive)
   - Existing Health Cover: e.g., 3.0 lakhs
   - Emergency Fund: e.g., 15000
   - Click "Continue"

6. **Dashboard** (Main App)
   - View recent expenses
   - Quick action cards
   - Navigation: Dashboard | Chat | Activity Log

7. **Chat with Hemara**
   - Click "Ask Hemara" or Chat tab
   - Try these queries:
     - "what is my sip budget?"
     - "compare mutual funds"
     - "estimate insurance gap"
     - "give me a full plan"
     - "logged 500 for groceries" (log expense)

8. **Confirm Recommendations**
   - Review recommendation card
   - Click "Confirm" to save
   - Check Activity Log to see audit trail

9. **View Activity Log**
   - See all agent activities
   - View reasoning traces
   - Check guardrail flags

---

## 🧪 Testing

### Backend Tests
```powershell
cd Hemara

# Run all tests
python -m pytest -v
# Result: 104 passed

# Run specific test file
python -m pytest tests/test_agent_budget_sip.py -v

# Run with coverage
python -m pytest --cov=hemara --cov-report=html
```

### Frontend Tests
```powershell
cd hemarafrontend

# Analyze code
flutter analyze

# Run tests (if test files exist)
flutter test
```

### Integration Tests
See `INTEGRATION_TEST_RESULTS.md` for detailed API testing

---

## 🐛 Troubleshooting

### Backend Issues

#### Port Already in Use
```powershell
# Check what's using port 8731
netstat -ano | findstr :8731

# Kill process by PID
taskkill /PID <PID> /F

# Or use different port
uvicorn api:app --host 127.0.0.1 --port 8732
```

#### Database Errors
```powershell
# Ensure USE_SQLITE=1 in .env
echo $env:USE_SQLITE
# Should output: 1

# Check database file exists
ls data/hemara.db

# Delete and recreate (if corrupted)
rm data/hemara.db
# Restart backend - will auto-create
```

#### Import Errors
```powershell
# Verify all packages installed
pip list | findstr langgraph

# Reinstall if needed
pip install -r requirements.txt
```

#### Backend Won't Start
```powershell
# Check Python version
python --version
# Should be 3.10+

# Check working directory
pwd
# Should be: ...\Hemara

# Try with full module path
python -m uvicorn api:app --host 127.0.0.1 --port 8731
```

---

### Frontend Issues

#### Flutter Not Found
```powershell
# Check Flutter installation
flutter --version

# Add to PATH if needed
$env:Path += ";C:\src\flutter\bin"

# Verify
flutter doctor -v
```

#### Dependencies Won't Resolve
```powershell
# Clear cache
flutter pub cache clean

# Retry
flutter pub get

# If still fails, update Flutter
flutter upgrade
```

#### Build Fails
```powershell
# Clean and rebuild
flutter clean
flutter pub get
flutter build web --release
```

#### Chrome Not Opening
```powershell
# List available devices
flutter devices

# Should show Chrome

# If not, ensure Chrome is installed
# Try manual launch: flutter run -d web-server
# Then open: http://localhost:8080
```

---

### Integration Issues

#### CORS Errors
```powershell
# Check backend .env
# Ensure: FRONTEND_ORIGIN=http://localhost:*

# Restart backend after .env changes
```

#### API 404 Errors
```powershell
# Verify backend is running
curl http://127.0.0.1:8731/health
# Should return: {"status":"ok"}

# Check backend logs
cat logs/hemara.log
```

#### Frontend Can't Reach Backend
```powershell
# Check backend URL in browser console
# Should call: http://127.0.0.1:8731 (not localhost)

# Verify backend is listening
# Backend terminal should show: Uvicorn running on http://127.0.0.1:8731
```

---

## 📊 Monitoring

### Backend Logs
```powershell
# View live logs (if running with --reload)
# Check terminal output

# View log file
cat Hemara/logs/hemara.log

# Tail logs
Get-Content Hemara/logs/hemara.log -Wait -Tail 20
```

### Frontend Logs
```powershell
# Browser console (F12 → Console)
# Shows API calls, errors, debug messages

# Flutter DevTools
# When frontend running, press 'h' for help
# Press 'd' to open DevTools in browser
```

---

## 🔐 Security Notes

### Development Mode (Current)
- ✅ SQLite database (local file)
- ✅ No authentication (simplified for dev)
- ✅ CORS allows all localhost ports
- ✅ No HTTPS (HTTP only)

### Production Recommendations
- ⚠️ Use PostgreSQL with proper credentials
- ⚠️ Implement real authentication (JWT, OAuth)
- ⚠️ Restrict CORS to specific domain
- ⚠️ Enable HTTPS/TLS
- ⚠️ Add rate limiting
- ⚠️ Set real ANTHROPIC_API_KEY
- ⚠️ Use environment secrets manager

---

## 📱 Platform Support

### Current (Verified Working)
- ✅ **Web** (Chrome) - Primary target
- ✅ **Backend** (Windows, SQLite)

### Future Platforms (Flutter Supports)
- 📱 Android (need Android SDK)
- 📱 iOS (need macOS + Xcode)
- 💻 Windows Desktop (need Developer Mode enabled)
- 💻 macOS Desktop
- 💻 Linux Desktop

---

## 🎓 Key Endpoints Reference

### Backend API (http://127.0.0.1:8731)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Health check |
| `/auth/signup` | POST | Create user |
| `/auth/login` | POST | Login user |
| `/users/{id}` | GET | Get user profile |
| `/users/{id}` | PUT | Update profile |
| `/users/{id}/consent` | GET | Check consent status |
| `/users/{id}/consent/accept` | POST | Accept consent |
| `/users/{id}/transactions` | GET | Get expense list |
| `/users/{id}/audit` | GET | Get activity log |
| `/chat/turn` | POST | Send chat message |
| `/chat/confirm` | POST | Confirm recommendation |

**API Documentation**: Available at http://127.0.0.1:8731/docs (FastAPI Swagger UI)

---

## 🚦 Current Status

### Servers Running ✅
- Backend: http://127.0.0.1:8731 (Terminal 2)
- Frontend: http://localhost:8080 (Terminal 3)

### To Access Now
Just open Chrome and go to: **http://localhost:8080**

### To Stop Servers
```powershell
# In each terminal window, press:
Ctrl + C
```

### To Restart Servers
Follow "Quick Start" commands at the top of this document.

---

## 📞 Need Help?

### Documentation
- `README_INTEGRATION.md` - Integration summary
- `INTEGRATION_TEST_RESULTS.md` - Test results
- `FINAL_INTEGRATION_REPORT.md` - Technical details
- `QUICK_START.md` - Quick reference

### Logs
- Backend: `Hemara/logs/hemara.log`
- Frontend: Browser console (F12)

### API Docs
- Swagger UI: http://127.0.0.1:8731/docs
- ReDoc: http://127.0.0.1:8731/redoc

---

**Application is Ready to Use!** 🎉  
Open http://localhost:8080 and start exploring Hemara's financial intelligence features.
