import { Client } from './voiceClient.js';
import { IClientListener } from './voiceClient.js';

const authPanel   = document.getElementById("authPanel")!;
const mainPanel   = document.getElementById("mainPanel")!;
const usernameInput = document.getElementById("usernameInput") as HTMLInputElement;
const passwordInput = document.getElementById("passwordInput") as HTMLInputElement;
const loginBtn    = document.getElementById("loginBtn")!;
const registerBtn = document.getElementById("registerBtn")!;
const authError   = document.getElementById("authError")!;
const userInfo    = document.getElementById("userInfo")!;
const logoutBtn   = document.getElementById("logoutBtn")!;
const modelSelect = document.getElementById("modelSelect") as HTMLSelectElement;
const statusDot   = document.getElementById("statusDot")!;
const statusText  = document.getElementById("statusText")!;
const chatLog     = document.getElementById("chatLog")!;
const connectBtn  = document.getElementById("connectBtn")!;
const historyBtn  = document.getElementById("historyBtn")!;

let client: Client | null = null;
let currentToken: string | null = null;

const STATUS_COLORS: Record<string, string> = {
  "connected":    "#4caf50",
  "user speaking":"#1976d2",
  "ai speaking":  "#ff9800",
  "prepared":     "#4caf50",
  "disconnected": "#ccc",
  "error":        "#f44336",
};

function setStatus(status: string) {
  statusText.textContent = status;
  statusDot.style.background = STATUS_COLORS[status] || "#ccc";
}

function appendLog(text: string, cls: "user-msg" | "ai-msg" | "sys-msg") {
  const div = document.createElement("div");
  div.className = `log-entry ${cls}`;
  div.textContent = text;
  chatLog.appendChild(div);
  chatLog.scrollTop = chatLog.scrollHeight;
}

async function callAuth(path: string): Promise<any> {
  const BACKEND_URL = "http://localhost:8000";
  const res = await fetch(`${BACKEND_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: usernameInput.value.trim(), password: passwordInput.value })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "오류 발생");
  return data;
}

loginBtn.addEventListener("click", async () => {
  authError.textContent = "";
  try {
    const data = await callAuth("/auth/login");
    currentToken = data.token;
    localStorage.setItem("va_token", data.token);
    localStorage.setItem("va_username", data.username);
    showMain(data.username);
  } catch (e: any) {
    authError.textContent = e.message;
  }
});

registerBtn.addEventListener("click", async () => {
  authError.textContent = "";
  try {
    await callAuth("/auth/register");
    authError.style.color = "green";
    authError.textContent = "가입 완료! 로그인하세요.";
  } catch (e: any) {
    authError.style.color = "red";
    authError.textContent = e.message;
  }
});

logoutBtn.addEventListener("click", () => {
  localStorage.removeItem("va_token");
  localStorage.removeItem("va_username");
  currentToken = null;
  client?.Close();
  client = null;
  mainPanel.style.display = "none";
  authPanel.style.display = "block";
  setStatus("disconnected");
  chatLog.innerHTML = "";
});

function showMain(username: string) {
  authPanel.style.display = "none";
  mainPanel.style.display = "block";
  userInfo.textContent = `👤 ${username}`;
  setStatus("disconnected");
}

const savedToken = localStorage.getItem("va_token");
const savedUser  = localStorage.getItem("va_username");
if (savedToken && savedUser) {
  currentToken = savedToken;
  showMain(savedUser);
}

const voiceListener: IClientListener = {
  onStatusChange(status: string) { setStatus(status); },
  onUserTextMessage(text: string) { appendLog(text, "user-msg"); },
  onAITextMessage(text: string)   { appendLog(text, "ai-msg"); },
  onHistoryData(items: {role: string, content: string, created_at: number}[]) {
    chatLog.innerHTML = "";
    if (items.length === 0) {
      appendLog("대화 기록이 없습니다.", "sys-msg");
      return;
    }
    for (const item of items) {
      appendLog(item.content, item.role === "user" ? "user-msg" : "ai-msg");
    }
  }
};

connectBtn.addEventListener("click", () => {
  if (!currentToken) return;
  const wsUrl = `ws://localhost:8000/ws?token=${currentToken}`;
  client = new Client(wsUrl, voiceListener);
  client.Open();
  setStatus("connecting");
});

historyBtn.addEventListener("click", () => {
  client?.requestHistory();
});

modelSelect.addEventListener("change", () => {
  client?.setModel(modelSelect.value);
});
