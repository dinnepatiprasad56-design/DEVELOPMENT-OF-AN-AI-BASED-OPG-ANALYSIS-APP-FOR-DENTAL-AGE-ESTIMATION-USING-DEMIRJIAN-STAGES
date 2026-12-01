# AI-Based OPG Analysis App for Dental Age Estimation Using Demirjian Stages

- **Student:** Gandla Nagaraj Chetty Hari
- **Registration Number:** 192311402
- **Project Guide:** Dr. P. Kalaivani

## Architecture (Single Shared Backend)

Both the **Android App (React Native + Expo + TypeScript)** and the **Web App (React + TypeScript + Vite + Tailwind CSS)** communicate exclusively with **one centralized FastAPI backend**, backed by the shared **Firebase (`pdd-dental-ai`)** project:

```text
Android App (mobile/, Expo + RN) ──┐
                                   ├──▶ FastAPI Backend (backend/, :8000) ──▶ Firebase Auth / Firestore / Storage
Web App (web/, React + Vite :5173) ┘       ├── OpenCV OPG Preprocessing & Mandibular 7-Tooth Extraction (31–37)
                                           ├── PyTorch DemirjianStageNet Interface (weights status checked honestly)
                                           ├── Demirjian (1973) Sex-Specific Maturity Scoring & Age Conversion
                                           └── ReportLab Clinical PDF Report Generator
```

## Local Launch Commands

### Terminal 1 — Shared FastAPI Backend (`http://localhost:8000`)
```powershell
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
- API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

### Terminal 2 — Web Application (`http://localhost:5173`)
```powershell
cd web
npm install
npm run dev -- --host 0.0.0.0
```

### Terminal 3 — Android Application (Android Studio / Emulator + Expo)
```powershell
cd mobile
npm install
npx expo start --android
```
- Or open `mobile/android` directly in **Android Studio**, sync Gradle, and run on the Android emulator (`http://10.0.2.2:8000` is preconfigured for the emulator loopback).
