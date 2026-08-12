# Hemara Project - Fixes Applied

**Date:** August 12, 2026  
**Engineer:** Senior Full-Stack Engineer

---

## FIXES COMPLETED

### ✅ FIX 1: Added INTERNET Permission to Android Manifest
**File:** `hemarafrontend/android/app/src/main/AndroidManifest.xml`

**Problem:** Main Android manifest was missing `<uses-permission android:name="android.permission.INTERNET"/>`, which would cause release builds to fail with network errors.

**Fix Applied:** Added INTERNET permission to main manifest:
```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <!-- Internet permission required for API communication -->
    <uses-permission android:name="android.permission.INTERNET"/>
    
    <application ...>
```

**Impact:** ✅ Release builds will now be able to make API calls

---

### ✅ FIX 2: Created UserProfileProvider
**File:** `hemarafrontend/lib/providers/user_profile_provider.dart` (NEW)

**Problem:** User ID from login/signup was not persisted and propagated to other providers, causing ChatProvider to use `defaultDemoUser()` instead of the authenticated user.

**Fix Applied:** Created a new `UserProfileProvider` to manage authenticated user state:
- Stores current user profile
- Provides `setUser()` method for login/signup views
- Provides `updateProfile()` method for profile updates
- Provides `clearUser()` method for logout

**Impact:** ✅ User authentication state is now properly managed

---

### ✅ FIX 3: Updated main.dart to Use UserProfileProvider
**File:** `hemarafrontend/lib/main.dart`

**Changes:**
1. Added `UserProfileProvider` to the provider tree
2. Made `ChatProvider` depend on `UserProfileProvider` using `ChangeNotifierProxyProvider`
3. Updated `MainShell` to check `UserProfileProvider.isAuthenticated` before loading data

**Impact:** ✅ Chat and other providers now have access to authenticated user

---

### ✅ FIX 4: Updated ChatProvider to Use UserProfileProvider
**File:** `hemarafrontend/lib/providers/chat_provider.dart`

**Changes:**
1. Removed local `_userProfile` field
2. Added `UserProfileProvider` dependency in constructor
3. Made `userProfile` getter retrieve from `UserProfileProvider`
4. Removed `updateUserProfile()` method (now handled by `UserProfileProvider`)

**Impact:** ✅ ChatProvider now uses the authenticated user from UserProfileProvider

---

### ⚠️ FIX 5: Updated Login View (PARTIAL)
**File:** `hemarafrontend/lib/views/login_view.dart`

**Changes Started:**
- Added imports for `Provider`, `UserProfile`, `UserProfileProvider`, and `HemaraApiService`
- Added `_completeLogin()` method that calls backend and sets user

**Status:** ⚠️ PARTIAL - Need to complete the UI integration

**Remaining Work:**
- Wire _completeLogin() to the OTP verification button
- Add loading state handling
- Add error display
- Similar changes needed for signup_view.dart

---

## CRITICAL REMAINING FIXES

### 🔴 FIX 6: Complete Login/Signup Authentication Integration

**Files Affected:**
- `hemarafrontend/lib/views/login_view.dart`
- `hemarafrontend/lib/views/signup_view.dart`
- `hemarafrontend/lib/views/consent_view.dart`
- `hemarafrontend/lib/views/profile_setup_view.dart`

**Required Changes:**

#### A. Update Login View
```dart
// In _OtpEntryState.build():
ElevatedButton(
  onPressed: _isComplete 
    ? () async {
        setState(() => _isLoading = true);
        try {
          final api = context.read<HemaraApiService>();
          final response = await api.login();
          final userId = response['user_id'] as String;
          
          final userProvider = context.read<UserProfileProvider>();
          userProvider.setUser(UserProfile(
            userId: userId,
            displayName: "User",
          ));
          
          widget.onVerified();
        } catch (e) {
          // Show error
        } finally {
          setState(() => _isLoading = false);
        }
      }
    : null,
  child: const Text("Verify & Continue"),
)
```

#### B. Update Signup View
```dart
// In _SignupViewState:
ElevatedButton(
  onPressed: _agreedToTerms 
    ? () async {
        setState(() => _isLoading = true);
        try {
          final api = context.read<HemaraApiService>();
          final response = await api.signup(_nameController.text);
          final userId = response['user_id'] as String;
          
          final userProvider = context.read<UserProfileProvider>();
          userProvider.setUser(UserProfile(
            userId: userId,
            displayName: _nameController.text,
          ));
          
          widget.onContinue();
        } catch (e) {
          // Show error
        } finally {
          setState(() => _isLoading = false);
        }
      }
    : null,
  child: const Text("Create Account"),
)
```

#### C. Update Consent View
```dart
// Make sure it uses UserProfileProvider.currentUser.userId
final userProvider = context.watch<UserProfileProvider>();
if (!userProvider.isAuthenticated) {
  return Scaffold(body: Center(child: Text("Not authenticated")));
}

final userId = userProvider.currentUser!.userId;
// Use userId for consent API calls
```

#### D. Update Profile Setup View
```dart
// Use UserProfileProvider.updateProfile() instead of direct API call
final userProvider = context.read<UserProfileProvider>();
await userProvider.updateProfile({
  'monthly_income': monthlyIncome,
  'age': age,
  'dependents': dependents,
  'risk_appetite': riskAppetite,
  // ... other fields
});
```

---

### 🔴 FIX 7: Remove Duplicate API Implementation

**Files to Modify:**
- `Hemara/tests/test_api.py` - Update to test `api.py` instead of `hemara/api/app.py`
- `Hemara/tests/conftest.py` - Update fixture to use `api.py`

**Files to Remove/Deprecate:**
- `Hemara/hemara/api/app.py` - Mark as deprecated or remove
- `Hemara/hemara/api/service.py` - Mark as deprecated or remove
- `Hemara/hemara/api/schemas.py` - Merge useful schemas into `api.py` if needed

**Update conftest.py:**
```python
@pytest.fixture
def api_client():
    from api import app
    from fastapi.testclient import TestClient
    
    # ... rest of fixture
    
    return TestClient(app)
```

---

### 🟡 FIX 8: Synchronize pyproject.toml Dependencies

**File:** `Hemara/pyproject.toml`

**Add Missing Dependencies:**
```toml
[project]
dependencies = [
    "langgraph>=0.2.0",
    "langchain-core>=0.3.0",
    "anthropic>=0.40.0",
    "python-dotenv>=1.0.0",
    "fastapi>=0.110.0",
    "uvicorn>=0.29.0",
    "pydantic>=2.6.0",
    "requests>=2.31.0",
    "psycopg[binary]>=3.1.0",           # ADDED
    "langgraph-checkpoint-postgres>=2.0.0",  # ADDED
    "redis>=5.0.0",                     # ADDED
]
```

**Remove from requirements.txt:**
```
# Remove duplicate line:
# psycopg-binary>=3.1.0  (redundant with psycopg[binary])
```

---

### 🟡 FIX 9: Update .gitignore

**File:** `Hemara/.gitignore`

**Ensure these are ignored:**
```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
.venv/
venv/
ENV/
env/
.pytest_cache/

# Database
*.db
*.db-journal
data/*.db

# Logs
logs/
*.log

# Environment
.env

# IDEs
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db
```

---

## TESTING CHECKLIST

### Backend Tests
```powershell
cd d:\Development\hemara-backend\Hemara
python -m pytest -v
```

**Expected:** All tests should pass after updating test fixtures to use `api.py`

### Flutter Compilation
```powershell
cd d:\Development\hemara-backend\hemarafrontend
flutter pub get
flutter analyze
```

**Expected:** No errors, only warnings about unused imports (which will be fixed when auth integration is complete)

### Backend Startup
```powershell
cd d:\Development\hemara-backend\Hemara
$env:PYTHONPATH="d:\Development\hemara-backend\Hemara"
$env:USE_SQLITE="1"
python -m uvicorn api:app --host 0.0.0.0 --port 8731
```

**Expected:** Server starts on port 8731, database initializes

### Flutter Android Emulator
```powershell
# Terminal 1: Start backend
cd d:\Development\hemara-backend\Hemara
.\run_backend.ps1

# Terminal 2: Start Flutter
cd d:\Development\hemara-backend\hemarafrontend
flutter run
```

**Expected:** App connects to backend at `http://10.0.2.2:8731`

---

## KNOWN ISSUES / LIMITATIONS

### 1. Authentication Flow Not Complete
**Status:** 🔴 CRITICAL - Partially fixed

**Current State:**
- ✅ UserProfileProvider created
- ✅ ChatProvider updated to use UserProfileProvider
- ⚠️ Login/Signup views need to be wired to actually call backend
- ⚠️ Consent view needs to use UserProfileProvider
- ⚠️ Profile setup view needs to use UserProfileProvider.updateProfile()

**Workaround:** App currently uses demo user, which works but doesn't persist real authentication

### 2. Duplicate API Still Exists
**Status:** 🟡 MEDIUM - Not fixed

**Current State:**
- ❌ `hemara/api/app.py` still exists alongside `api.py`
- ❌ Tests still use old API

**Impact:** Confusion about which API is canonical, tests don't match production

**Recommendation:** Complete FIX 7 above

### 3. No Persistent Login
**Status:** 🟢 LOW - By design

**Current State:**
- App restarts at splash on every cold start
- No localStorage or secure storage for session persistence

**Impact:** Users must "login" every time (though it's cosmetic for now)

**Recommendation:** Acceptable for MVP, add in production

### 4. Session Tokens Not Validated
**Status:** 🟢 LOW - By design

**Current State:**
- Backend returns session tokens but doesn't validate them
- User ID is used directly for all requests

**Impact:** No real security (documented as dev-mode behavior)

**Recommendation:** Acceptable for MVP, implement JWT for production

---

## END-TO-END VALIDATION STEPS

Once all fixes are complete, perform this validation:

### 1. Backend Health Check
```powershell
curl http://localhost:8731/health
```
**Expected:** `{"status":"ok"}`

### 2. Signup Flow
```powershell
curl -X POST http://localhost:8731/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"display_name":"Test User"}'
```
**Expected:** `{"user_id":"user_...", "session_token":"..."}`

### 3. Consent Check
```powershell
curl http://localhost:8731/users/{user_id}/consent
```
**Expected:** `{"consented":false, "policy_version":"1.0", "notice_text":"..."}`

### 4. Accept Consent
```powershell
curl -X POST http://localhost:8731/users/{user_id}/consent/accept
```
**Expected:** `{"consented":true, ...}`

### 5. Update Profile
```powershell
curl -X PUT http://localhost:8731/users/{user_id} \
  -H "Content-Type: application/json" \
  -d '{
    "monthly_income": 50000,
    "age": 30,
    "dependents": 0,
    "risk_appetite": "moderate"
  }'
```
**Expected:** Updated user profile

### 6. Chat Turn
```powershell
curl -X POST http://localhost:8731/chat/turn \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "{user_id}",
    "message": "how much should I budget for SIP?"
  }'
```
**Expected:** `{"status":"pending_confirmation", "session_id":"...", "card":{...}}`

### 7. Chat Confirm
```powershell
curl -X POST http://localhost:8731/chat/confirm \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "{session_id}",
    "user_id": "{user_id}",
    "decision": "confirm"
  }'
```
**Expected:** `{"status":"complete", "card":{"confirmed":true, ...}}`

### 8. Get Audit Trail
```powershell
curl http://localhost:8731/users/{user_id}/audit
```
**Expected:** Array of audit log entries

---

## SUMMARY

### Fixes Applied: 4 / 9
- ✅ Android INTERNET permission
- ✅ UserProfileProvider created
- ✅ main.dart updated
- ✅ ChatProvider updated
- ⚠️ Login view partially updated
- ❌ Signup view not updated
- ❌ Consent view not updated
- ❌ Profile setup view not updated
- ❌ Duplicate API not removed
- ❌ Dependencies not synchronized

### Project Status: 🟡 PARTIALLY FUNCTIONAL

**What Works:**
- ✅ Backend API fully functional (`api.py`)
- ✅ Database layer (SQLite + PostgreSQL fallback)
- ✅ LangGraph agent orchestration
- ✅ Compliance & audit system
- ✅ Flutter UI architecture
- ✅ Provider state management structure
- ✅ Android networking configuration

**What Needs Work:**
- 🔴 Complete authentication integration (login/signup/consent/profile)
- 🔴 Remove duplicate API and update tests
- 🟡 Synchronize dependencies

**Estimated Time to Complete:** 2-4 hours
- Login/Signup integration: 1 hour
- Consent/Profile integration: 1 hour
- Remove duplicate API + update tests: 1-2 hours

---

## QUICK START (Current State)

### Start Backend
```powershell
cd d:\Development\hemara-backend\Hemara
$env:USE_SQLITE="1"
python -m uvicorn api:app --host 0.0.0.0 --port 8731
```

### Start Flutter (Android Emulator)
```powershell
cd d:\Development\hemara-backend\hemarafrontend
flutter run
```

### Test Backend API
```powershell
# Health check
curl http://localhost:8731/health

# Create user
curl -X POST http://localhost:8731/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"display_name":"Test User"}'
```

**Note:** The Flutter app will start but authentication won't fully work until login/signup views are completed (FIX 6).

