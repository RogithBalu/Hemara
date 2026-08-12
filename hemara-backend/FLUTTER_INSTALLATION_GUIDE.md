# Flutter Installation & Integration Testing Guide

## Current Status
✓ **Backend**: Fully operational (104/104 tests passing)  
✓ **Frontend Code**: Audited and bug-fixed  
⚠ **Flutter SDK**: NOT INSTALLED - Required to proceed

---

## Step 1: Install Flutter SDK

### Windows Installation

1. **Download Flutter SDK**:
   - Visit: https://docs.flutter.dev/get-started/install/windows
   - Download Flutter SDK (stable channel, version 3.12.2 or newer)
   - Extract to: `C:\src\flutter` (recommended, or choose your location)

2. **Add to PATH**:
   ```powershell
   # Add Flutter to your PATH environment variable
   $env:Path += ";C:\src\flutter\bin"
   
   # Or permanently add via System Properties:
   # Control Panel → System → Advanced → Environment Variables
   # Edit "Path" variable, add: C:\src\flutter\bin
   ```

3. **Verify Installation**:
   ```powershell
   flutter doctor -v
   ```
   
   Expected output:
   ```
   [✓] Flutter (Channel stable, 3.x.x)
   [✓] Windows Version (Installed version of Windows is ...)
   [✓] Android toolchain (optional for web-only testing)
   [✓] Chrome (required for web testing)
   [✓] Visual Studio (optional for Windows desktop apps)
   [✓] Connected device (1 available)
   [✓] Network resources
   ```

4. **Accept Android Licenses** (if using Android):
   ```powershell
   flutter doctor --android-licenses
   ```

---

## Step 2: Resolve Flutter Dependencies

```powershell
cd C:\Users\Admin\Desktop\hemara-backend\hemarafrontend
flutter pub get
```

### Expected Output (Success):
```
Running "flutter pub get" in hemarafrontend...
Resolving dependencies...
+ provider 6.1.2
+ google_fonts 6.2.1
+ http 1.2.1
+ intl 0.19.0
+ cupertino_icons 1.0.8
Changed X dependencies!
```

### If Conflicts Occur:
```powershell
# Try upgrading packages
flutter pub upgrade

# If specific package conflict, update pubspec.yaml
# Example: provider version mismatch
# Change: provider: ^6.1.2
# To:     provider: ^6.1.0 (or whatever version resolves)

# Then retry
flutter pub get
```

---

## Step 3: Static Analysis

```powershell
flutter analyze
```

### Expected Output (Success):
```
Analyzing hemarafrontend...
No issues found!
```

### If Errors Found:
Fix each error before proceeding. Common issues:

**Type Errors**:
```dart
// Error: The argument type 'int' can't be assigned to 'String'
String value = someInt;  // ❌

// Fix:
String value = someInt.toString();  // ✓
```

**Null Safety**:
```dart
// Error: The property 'name' can't be unconditionally accessed
String name = user.name;  // ❌ if user.name is nullable

// Fix:
String name = user.name ?? 'Unknown';  // ✓ provide default
String? name = user.name;              // ✓ or make nullable
```

**Unused Imports**:
```dart
// Warning: Unused import
import 'package:flutter/material.dart';  // ❌ if not used

// Fix: Remove the import
```

After fixing, re-run `flutter analyze` until clean.

---

## Step 4: Build for Web

```powershell
flutter build web --release
```

### Expected Output (Success):
```
Compiling lib\main.dart for the Web...
Built build\web
```

### If Build Fails:
- Read error message carefully
- Check file:line referenced in error
- Try `flutter clean` then rebuild:
  ```powershell
  flutter clean
  flutter pub get
  flutter build web --release
  ```

---

## Step 5: Integration Testing

### Terminal 1 - Start Backend
```powershell
cd C:\Users\Admin\Desktop\hemara-backend\Hemara
$env:USE_SQLITE=1
uvicorn api:app --host 127.0.0.1 --port 8731 --reload
```

**Wait for**:
```
INFO:     Uvicorn running on http://127.0.0.1:8731
INFO:graph: API startup complete: DB ready, graph compiled
```

### Terminal 2 - Start Frontend
```powershell
cd C:\Users\Admin\Desktop\hemara-backend\hemarafrontend
flutter run -d chrome
```

**Alternative** (if flutter run doesn't work):
```powershell
# Serve the built web version
cd build\web
python -m http.server 8080
# Then open browser to: http://localhost:8080
```

---

## Step 6: Manual Test Flow

### Test Checklist

#### 1. Splash & Navigation
- [ ] App loads, shows splash screen
- [ ] Auto-advances to login screen (after ~2 seconds)
- [ ] "Sign Up" and "Login" buttons visible

#### 2. Signup Flow
- [ ] Tap "Sign Up" button
- [ ] Enter name: "Test User"
- [ ] Tap "Create Account"
- [ ] Check browser console for: `POST http://127.0.0.1:8731/auth/signup`
- [ ] Should navigate to Consent screen

**Backend verification**:
```powershell
# In backend terminal, should see:
# INFO:     127.0.0.1:xxxxx - "POST /auth/signup HTTP/1.1" 200 OK
```

#### 3. Consent Flow
- [ ] Read consent notice (should show real backend text, not placeholder)
- [ ] Tap "I Accept" button
- [ ] Check console for: `POST http://127.0.0.1:8731/users/{id}/consent/accept`
- [ ] Should navigate to Profile Setup screen

#### 4. Profile Setup
Fill in form:
- [ ] Monthly Income: 70000
- [ ] Age: 29
- [ ] Dependents: 1
- [ ] Risk Appetite: Moderate
- [ ] Existing Health Cover: 3.0 lakhs
- [ ] Emergency Fund: 15000

- [ ] Tap "Continue" button
- [ ] Check console for: `PUT http://127.0.0.1:8731/users/{id}`
- [ ] Should navigate to Dashboard (main app)

#### 5. Dashboard View
- [ ] Dashboard loads with welcome message
- [ ] Shows "Recent Expenses" section (empty on first run)
- [ ] Shows quick action cards/buttons
- [ ] Bottom navigation shows: Dashboard, Chat, Activity Log

#### 6. Chat - SIP Budget Query
- [ ] Tap bottom nav "Chat" tab (or "Ask Hemara" button)
- [ ] Type: "what is my SIP budget?"
- [ ] Tap send button
- [ ] Check console for: `POST http://127.0.0.1:8731/chat/turn`
- [ ] Should show recommendation card with:
  - SIP range (₹X,XXX - ₹Y,YYY)
  - Reasoning traces (agent thoughts)
  - Guardrail flags (if any, e.g., "low emergency fund")
  - Disclaimer text at bottom
  - "Confirm" and "Decline" buttons

#### 7. Confirm Recommendation
- [ ] Tap "Confirm" button
- [ ] Check console for: `POST http://127.0.0.1:8731/chat/confirm`
- [ ] Should show confirmation message: "✓ Recommendation acknowledged..."
- [ ] Buttons should disappear (already confirmed)

#### 8. Log Expense
- [ ] In chat, type: "logged 500 for groceries"
- [ ] Tap send
- [ ] Check console for: `POST http://127.0.0.1:8731/chat/turn`
- [ ] Should show: "Expense logged" or similar

#### 9. View Transactions
- [ ] Tap bottom nav "Dashboard" tab
- [ ] Should now show 1 recent expense:
  - Category: groceries
  - Amount: ₹500
  - Timestamp: just now

**Verify real data**:
```powershell
# Test backend directly:
curl http://127.0.0.1:8731/users/{USER_ID}/transactions
# Should return JSON array with the grocery expense
```

#### 10. Activity Log / Audit Trail
- [ ] Tap bottom nav "Activity Log" tab (or "Transparency Log")
- [ ] Check console for: `GET http://127.0.0.1:8731/users/{id}/audit`
- [ ] Should show at least 2 entries:
  1. "Consent granted" (local entry)
  2. "Financial profile saved" (local entry)
  3. Budget SIP calculation (server entry)
  4. Expense logged (server entry)
- [ ] Each entry shows:
  - Node name (e.g., "budget_sip", "orchestrator")
  - Event description
  - Timestamp (local time)
  - Expandable details (input/output/reasoning summaries)

---

## Step 7: Data Verification

### Backend Data Check
```powershell
# Get user profile
curl http://127.0.0.1:8731/users/USER_ID

# Get transactions
curl http://127.0.0.1:8731/users/USER_ID/transactions

# Get audit trail
curl http://127.0.0.1:8731/users/USER_ID/audit?limit=50
```

### Frontend Verification
Open browser DevTools (F12):

**Network Tab**:
- [ ] All requests to `127.0.0.1:8731` show status 200
- [ ] No CORS errors
- [ ] Response bodies contain real data (not empty/mock)

**Console Tab**:
- [ ] No JavaScript errors (red messages)
- [ ] No Flutter framework errors
- [ ] Debug prints (if any) show expected values

**Elements Tab** (inspect UI):
- [ ] Recommendation cards show dynamic values (not "₹X,XXX" placeholder text)
- [ ] Expense amounts match backend data
- [ ] Timestamps are properly formatted (not raw ISO strings)

---

## Step 8: Error Handling Tests

### Test Backend Offline
1. Stop backend server (Ctrl+C in Terminal 1)
2. In frontend, try to send a chat message
3. [ ] Should show error: "Couldn't reach the Hemara backend at http://127.0.0.1:8731..."
4. [ ] App doesn't crash, UI remains responsive
5. Restart backend, retry → should work

### Test No Consent
1. Clear browser local storage (DevTools → Application → Local Storage → Clear)
2. Refresh app
3. Go through signup, but click "Back" on consent screen
4. Try to access chat
5. [ ] Should block access or redirect back to consent

### Test Invalid Input
1. In profile setup, enter invalid values:
   - Monthly income: 0 or negative
   - Age: 150 or negative
2. [ ] Should show validation errors
3. [ ] Cannot submit until fixed

---

## Troubleshooting

### Backend Issues

**Server won't start**:
```powershell
# Check if port is already in use
netstat -ano | findstr :8731

# If occupied, kill process or use different port
uvicorn api:app --host 127.0.0.1 --port 8732
# (Update frontend base URL accordingly)
```

**Database errors**:
```powershell
# Ensure USE_SQLITE=1 is set
echo $env:USE_SQLITE
# Should output: 1

# If not set:
$env:USE_SQLITE="1"

# Or add to .env file:
echo "USE_SQLITE=1" >> .env
```

**Import errors**:
```powershell
# Verify Python packages
pip list | findstr langgraph

# Should show:
# langgraph==1.2.10
# langgraph-checkpoint==4.2.0
# langgraph-checkpoint-postgres==3.1.2
```

---

### Frontend Issues

**flutter pub get fails**:
```powershell
# Clear pub cache
flutter pub cache clean

# Try again
flutter pub get

# If still fails, check Flutter SDK health
flutter doctor -v
```

**Build fails with "Gradle error"** (Android):
- Not needed for web testing, ignore
- Or update Android SDK tools if you need Android build

**Chrome not found**:
```powershell
# Flutter needs Chrome for web testing
# Download and install Chrome if not present
# Verify:
flutter devices
# Should list "Chrome" as available device
```

**CORS errors in browser console**:
- Check backend .env has: `FRONTEND_ORIGIN=http://localhost:*`
- Restart backend after changing .env
- Check browser console for exact CORS error message

**White screen on load**:
- Check browser console for JavaScript errors
- Verify backend is running (curl health endpoint)
- Check Flutter build completed successfully
- Try hard refresh: Ctrl+Shift+R

---

## Success Criteria

### All Tests Pass ✓
- [ ] Backend boots without errors
- [ ] Frontend compiles without errors
- [ ] `flutter analyze` shows no issues
- [ ] Signup flow completes
- [ ] Consent acceptance works
- [ ] Profile saves to backend
- [ ] Chat sends messages and receives responses
- [ ] Recommendation cards display with real data
- [ ] Expense logging works
- [ ] Dashboard shows real transactions
- [ ] Activity log shows real audit entries
- [ ] Error handling works (backend offline test)

### Data Flow Verified ✓
- [ ] Frontend → Backend: All POST/PUT requests succeed
- [ ] Backend → Frontend: All GET responses contain expected data
- [ ] No mock/hardcoded data where real endpoints exist
- [ ] Timestamps converted to local time
- [ ] Currency formatted correctly (₹ symbol, commas)

---

## Final Steps

### 1. Document Results
Create: `INTEGRATION_TEST_RESULTS.md`
```markdown
# Integration Test Results
Date: [DATE]
Tester: [YOUR NAME]

## Environment
- Flutter SDK: [VERSION from `flutter --version`]
- Backend: Python 3.10.11, 104/104 tests passing
- Database: SQLite (local dev)

## Test Results
[Copy checklist above and mark completed items]

## Issues Found
[List any bugs discovered during testing]

## Screenshots
[Attach screenshots of key screens: Dashboard, Chat, Activity Log]

## Conclusion
[Pass/Fail with summary]
```

### 2. Update FINAL_INTEGRATION_REPORT.md
Add section at end:
```markdown
## Integration Testing Complete ✓
- All manual tests passed
- Data flows verified
- Screenshots captured
- No critical issues found
```

### 3. Git Commit (if using version control)
```powershell
git add .
git commit -m "Complete frontend-backend integration testing

- Fixed Dart syntax error in API service
- Installed missing Python dependency
- All 104 backend tests passing
- Flutter builds successfully
- Full user flow tested and verified
- Data flow from backend to UI confirmed"
```

---

**End of Guide**
