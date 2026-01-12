// script.js – VOICE ASSISTANT (FINAL REWORKED VERSION)

const socket = io();
let isListening = false;
let isSpeaking = false;
let currentUtter = null;

// DOM elements
const micBtn = document.getElementById("micBtn");
const log = document.getElementById("log");
const holo = document.getElementById("holo");
const langSel = document.getElementById("lang");
const intro = document.getElementById("intro");
const app = document.getElementById("app");

const runWindow = document.getElementById("runWindow");
const outputFrame = document.getElementById("outputFrame");
const closeRunBtn = document.getElementById("closeRun");

// =======================
// INTRO → SHOW APP
// =======================
window.onload = () => {
    setTimeout(() => {
        if (intro) intro.classList.add("hidden");
        if (app) app.classList.remove("hidden");

        appendLog("System", "🤖 Jarvis Voice Assistant Ready!", "system");
        appendLog("System", "Click SPEAK button or press SPACEBAR to talk.", "system");
    }, 2000);
};

// =======================
// UTILS
// =======================

function escapeHTML(str = "") {
    return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
}

/**
 * Format AI reply:
 * - Preserve normal text (with <br>)
 * - If code block ```...``` present → pretty <pre> + return raw code string for Run Code
 */
function formatReplyWithCode(rawText = "") {
    const result = { html: "", code: null };

    if (!rawText.includes("```")) {
        // No code → just safe text
        const safe = escapeHTML(rawText).replace(/\n/g, "<br>");
        result.html = safe;
        return result;
    }

    // Extract first code block
    const codeMatch = rawText.match(/```[a-zA-Z0-9]*\n?([\s\S]*?)```/);
    let code = "";
    if (codeMatch && codeMatch[1]) {
        code = codeMatch[1];
        result.code = code;
    }

    const placeholder = "__JARVIS_CODE_BLOCK__";
    let textWithoutCode = rawText.replace(/```[a-zA-Z0-9]*\n?([\s\S]*?)```/, placeholder);

    let safeText = escapeHTML(textWithoutCode).replace(/\n/g, "<br>");
    const safeCode = escapeHTML(code);

    const codeHtml = `
<pre class="code-block">${safeCode}</pre>
    `;

    result.html = safeText.replace(placeholder, codeHtml);
    return result;
}

/**
 * Append log entry
 * - sender: "System" / "You" / "Jarvis"
 * - html: formatted text (already safe)
 * - type: "system" | "you" | "jarvis"
 * - codeToRun: raw HTML/CSS/JS code (for Run Code)
 */
function appendLog(sender, html, type = "system", codeToRun = null) {
    const wrapper = document.createElement("div");
    wrapper.className = "log-entry";

    const p = document.createElement("p");
    p.className = `log-${type.toLowerCase()}`;

    let icon = "";
    if (sender === "Jarvis") icon = "🤖 ";
    else if (sender === "You") icon = "👤 ";
    else if (sender === "System") icon = "⚙️ ";

    p.innerHTML = `<b>${icon}${sender}:</b> <span class="log-text">${html}</span>`;
    wrapper.appendChild(p);

    // If this message contains code, attach Run Code button
    if (codeToRun) {
        const runBtn = document.createElement("button");
        runBtn.textContent = "▶ Run Code";
        runBtn.className = "run-code-btn";
        runBtn.onclick = () => openRunWindow(codeToRun);
        wrapper.appendChild(runBtn);
    }

    // Latest first (prepend)
    log.prepend(wrapper);
}

/**
 * Open full-screen code preview
 */
function openRunWindow(code) {
    if (!code) return;
    outputFrame.srcdoc = code;
    runWindow.classList.add("active");
}

/**
 * Close code preview
 */
if (closeRunBtn) {
    closeRunBtn.onclick = () => {
        runWindow.classList.remove("active");
        outputFrame.srcdoc = "";
    };
}

// =======================
// TTS HANDLING (BROWSER)
// =======================

function speakTextSmart(replyText) {
    if (!("speechSynthesis" in window)) return;

    // Cancel any previous speech
    window.speechSynthesis.cancel();
    isSpeaking = false;
    currentUtter = null;

    let text = replyText || "";

    // If AI failed / no proper answer
    if (
        text.includes("AI request failed") ||
        text.includes("could not generate a response") ||
        text.trim().length === 0
    ) {
        text = "Sorry, I could not answer that.";
    } else if (text.includes("```")) {
        // If there's code, don't read full code
        text = "This is your code.";
    } else if (text.length > 240) {
        // Long answers → short voice
        text = text.slice(0, 220) + "...";
    }

    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = (langSel.value === "hi-IN") ? "hi-IN" : "en-US";
    utter.rate = 1.0;
    utter.pitch = 1.0;

    utter.onstart = () => {
        isSpeaking = true;
        micBtn.textContent = "⏹ Stop & Listen";
    };

    utter.onend = () => {
        isSpeaking = false;
        micBtn.textContent = "🎤 Speak";
    };

    utter.onerror = () => {
        isSpeaking = false;
        micBtn.textContent = "🎤 Speak";
    };

    currentUtter = utter;
    window.speechSynthesis.speak(utter);
}

// =======================
// SOCKET EVENTS
// =======================

socket.on("connect", () => {
    appendLog("System", "✅ Connected to Jarvis server", "system");
    micBtn.disabled = false;
    micBtn.textContent = "🎤 Speak";
});

socket.on("connected", () => {
    appendLog("System", "🟢 Connection established", "system");
});

socket.on("listening", () => {
    appendLog("Jarvis", "🎤 Listening... Speak now!", "jarvis");
    holo.classList.add("listen");
    micBtn.textContent = "🔴 Listening...";
    micBtn.disabled = true;
    isListening = true;
});

socket.on("transcript", (data) => {
    holo.classList.remove("listen");
    const text = data.text || "";
    if (text.trim() !== "") {
        appendLog("You", escapeHTML(text), "you");
    }
    isListening = false;
    micBtn.textContent = "🎤 Speak";
    micBtn.disabled = false;
});

socket.on("reply", (data) => {
    const reply = data.text || "";

    const { html, code } = formatReplyWithCode(reply);
    appendLog("Jarvis", html, "jarvis", code);

    // Voice: browser TTS (interruptable)
    speakTextSmart(reply);
});

socket.on("error", (data) => {
    appendLog("System", "❌ " + (data.msg || "Unknown error"), "system");
});

socket.on("disconnect", () => {
    appendLog("System", "🔴 Disconnected from server", "system");
    micBtn.disabled = true;
    micBtn.textContent = "🔌 Connecting...";
});

socket.on("reconnect", () => {
    appendLog("System", "🟢 Reconnected", "system");
    micBtn.disabled = false;
    micBtn.textContent = "🎤 Speak";
});

// =======================
// MIC BUTTON LOGIC
// =======================

micBtn.onclick = () => {
    // 🔹 If Jarvis is currently speaking → STOP speech & start listening immediately
    if (isSpeaking) {
        window.speechSynthesis.cancel();
        isSpeaking = false;
        micBtn.textContent = "🎤 Speak";

        appendLog("System", "🛑 Voice interrupted. Listening again...", "system");
        socket.emit("start_listen", { lang: langSel.value });
        holo.classList.add("listen");
        micBtn.disabled = true;
        isListening = true;
        return;
    }

    // 🔹 If already listening → ignore
    if (isListening) return;

    // 🔹 Normal case → start listening
    socket.emit("start_listen", { lang: langSel.value });
    appendLog("System", "Starting voice recognition...", "system");
    holo.classList.add("listen");
    micBtn.disabled = true;
    micBtn.textContent = "🔴 Listening...";
    isListening = true;
};

// =======================
// KEYBOARD SHORTCUTS
// =======================

document.addEventListener("keydown", (e) => {
    // SPACE = toggle speak / interrupt
    if (e.code === "Space") {
        e.preventDefault();
        micBtn.click();
    }

    // ESC = stop speaking only (no listen)
    if (e.key === "Escape") {
        if (isSpeaking && "speechSynthesis" in window) {
            window.speechSynthesis.cancel();
            isSpeaking = false;
            micBtn.textContent = "🎤 Speak";
            appendLog("System", "🔇 Voice stopped.", "system");
        }
    }
});
