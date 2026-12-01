import { getApp, getApps, initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";
import { getFirestore } from "firebase/firestore";
import { getStorage } from "firebase/storage";

// Shared Firebase project (pdd-dental-ai) used identically across Android and Web
const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || "AIzaSyC_2uoLow5rwySFz1-q8CuW9oCILtmEYLo",
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || "pdd-dental-ai.firebaseapp.com",
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || "pdd-dental-ai",
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET || "pdd-dental-ai.firebasestorage.app",
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || "697953311351",
  appId: import.meta.env.VITE_FIREBASE_APP_ID || "1:697953311351:web:6b55c6c7bdc024ee6a8472",
};

const app = !getApps().length ? initializeApp(firebaseConfig) : getApp();
export const auth = getAuth(app);
export const db = getFirestore(app);
export const storage = getStorage(app);
export default app;
