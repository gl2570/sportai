import {
  initializeApp
} from "https://www.gstatic.com/firebasejs/10.4.0/firebase-app.js";
import {
  getAuth,
  GoogleAuthProvider,
  signInWithPopup,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signOut,
  onAuthStateChanged
} from "https://www.gstatic.com/firebasejs/10.4.0/firebase-auth.js";
let auth;
let googleAuthProvider;
let currentUser = null;
initFirebase();
initAuth();

function initFirebase() {
  const firebaseConfig = {};
  initializeApp(firebaseConfig);
}

function initAuth() {
  auth = getAuth();
  googleAuthProvider = new GoogleAuthProvider();
  buildLoginUI();
  onAuthStateChanged(auth, (user) => {
    if (user) {
      currentUser = user;
      console.log("Logged in as", user.displayName || user.email, "UID:", user.uid);
      showApp(user);
    } else {
      currentUser = null;
      console.log("Not logged in");
      showLogin();
    }
  });
}

function buildLoginUI() {
  const loginDiv = document.createElement("div");
  loginDiv.id = "login-container";
  loginDiv.innerHTML = `
   <div class="login-card">
     <h1>AI vs AI Chess</h1>
     <p class="login-subtitle">Sign in to start</p>
     <input type="email" id="email" placeholder="Email" autocomplete="email" />
     <input type="password" id="password" placeholder="Password" autocomplete="current-password" />
     <div class="login-buttons">
       <button id="btn-signin-email">Sign In</button>
       <button id="btn-signup-email" class="secondary">Sign Up</button>
     </div>
     <div class="login-divider"><span>or</span></div>
     <button id="btn-signin-google" class="google-btn">
       <svg viewBox="0 0 48 48" width="20" height="20"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg>
       Sign in with Google
     </button>
     <p id="login-error" class="login-error"></p>
   </div>
 `;
  document.body.appendChild(loginDiv);
  document.getElementById("btn-signin-email").addEventListener("click", handleEmailSignIn);
  document.getElementById("btn-signup-email").addEventListener("click", handleEmailSignUp);
  document.getElementById("btn-signin-google").addEventListener("click", handleGoogleSignIn);
  document.getElementById("password").addEventListener("keydown", (e) => {
    if (e.key === "Enter") handleEmailSignIn();
  });
}

function showLoginError(msg) {
  const el = document.getElementById("login-error");
  if (el) el.textContent = msg;
}

function handleGoogleSignIn() {
  showLoginError("");
  signInWithPopup(auth, googleAuthProvider)
    .then((result) => console.log("Google sign-in success", result.user.email))
    .catch((error) => {
      console.error("Google sign-in error", error);
      showLoginError(error.message);
    });
}

function handleEmailSignIn() {
  showLoginError("");
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;
  if (!email || !password) {
    showLoginError("Please enter email and password.");
    return;
  }
  signInWithEmailAndPassword(auth, email, password)
    .then((result) => console.log("Email sign-in success", result.user.email))
    .catch((error) => {
      console.error("Email sign-in error", error);
      showLoginError(error.message);
    });
}

function handleEmailSignUp() {
  showLoginError("");
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;
  if (!email || !password) {
    showLoginError("Please enter email and password.");
    return;
  }
  if (password.length < 6) {
    showLoginError("Password must be at least 6 characters.");
    return;
  }
  createUserWithEmailAndPassword(auth, email, password)
    .then((result) => console.log("Email sign-up success", result.user.email))
    .catch((error) => {
      console.error("Email sign-up error", error);
      showLoginError(error.message);
    });
}

function showLogin() {
  sessionStorage.removeItem("email");
  const loginEl = document.getElementById("login-container");
  const appEl = document.getElementById("app-container");
  const userBar = document.getElementById("user-bar");
  if (loginEl) loginEl.style.display = "flex";
  if (appEl) appEl.style.display = "none";
  if (userBar) userBar.style.display = "none";
}

function showApp(user) {
  sessionStorage.setItem("email", user.email || "");
  const loginEl = document.getElementById("login-container");
  if (loginEl) loginEl.style.display = "none";
  let appEl = document.getElementById("app-container");
  if (!appEl) {
    appEl = document.createElement("div");
    appEl.id = "app-container";
    document.body.appendChild(appEl);
  }
  appEl.style.display = "block";
  let userBar = document.getElementById("user-bar");
  if (!userBar) {
    userBar = document.createElement("div");
    userBar.id = "user-bar";
    document.body.appendChild(userBar);
  }
  userBar.style.display = "flex";
  const name = user.displayName || user.email;
  const photoHTML = user.photoURL ?
    `<img src="${user.photoURL}" class="user-avatar" referrerpolicy="no-referrer" />` :
    `<div class="user-avatar-placeholder">${(name || "?")[0].toUpperCase()}</div>`;
  userBar.innerHTML = `
   ${photoHTML}
   <span class="user-name">${name}</span>
   <button id="btn-signout">Sign Out</button>
 `;
  document.getElementById("btn-signout").addEventListener("click", () => {
    signOut(auth).catch((err) => console.error("Sign out error", err));
  });
  let iframe = document.getElementById("game");
  if (!iframe) {
    iframe = document.createElement("iframe");
    iframe.id = "game";
    iframe.src = "./play";
    iframe.width = "100%";
    iframe.height = "1080";
    iframe.frameBorder = "0";
    appEl.appendChild(iframe);
  }
  iframe.style.display = "block";
  iframe.style.marginTop = "50px";
}
