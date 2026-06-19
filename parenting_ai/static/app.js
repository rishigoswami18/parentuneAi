const state = {
    token: localStorage.getItem("parenting_ai_token") || "",
    user: JSON.parse(localStorage.getItem("parenting_ai_user") || "null"),
    conversationId: localStorage.getItem("parenting_ai_conversation_id") || "",
};

const chatFeed = document.getElementById("chatFeed");
const askForm = document.getElementById("askForm");
const queryInput = document.getElementById("queryInput");
const authStatus = document.getElementById("authStatus");
const authMessage = document.getElementById("authMessage");
const signupForm = document.getElementById("signupForm");
const loginForm = document.getElementById("loginForm");
const latestResult = document.getElementById("latestResult");
const uploadForm = document.getElementById("uploadForm");
const documentInput = document.getElementById("documentInput");
const uploadMessage = document.getElementById("uploadMessage");

function setAuthStatus() {
    authStatus.textContent = state.user ? `Logged in: ${state.user.name}` : "Not logged in";
}

function setAuthTab(tab) {
    document.querySelectorAll(".auth-tab").forEach((button) => {
        button.classList.toggle("active", button.dataset.authTab === tab);
    });
    signupForm.classList.toggle("active", tab === "signup");
    loginForm.classList.toggle("active", tab === "login");
}

function appendMessage(role, text, payload = null) {
    const card = document.createElement("article");
    card.className = `chat-card ${role}`;

    const roleLabel = document.createElement("div");
    roleLabel.className = "chat-role";
    roleLabel.textContent = role === "user" ? "You" : "Assistant";

    const body = document.createElement("p");
    body.textContent = text;
    card.append(roleLabel, body);

    if (payload?.citations?.length) {
        const citationList = document.createElement("div");
        citationList.className = "citation-list";
        payload.citations.slice(0, 3).forEach((citation) => {
            const chip = document.createElement("span");
            chip.className = "citation-chip";
            chip.textContent = citation.title;
            citationList.appendChild(chip);
        });
        card.appendChild(citationList);
    }

    if (payload?.agent_trace?.verification) {
        const badges = document.createElement("div");
        badges.className = "result-badges";
        const badge = document.createElement("span");
        badge.className = "result-badge";
        badge.textContent = `Verified: ${payload.agent_trace.verification.verdict}`;
        badges.appendChild(badge);
        card.appendChild(badges);
    }

    chatFeed.appendChild(card);
    chatFeed.scrollTop = chatFeed.scrollHeight;
}

async function api(path, options = {}) {
    const headers = {
        "Content-Type": "application/json",
        ...(options.headers || {}),
    };
    if (state.token) {
        headers.Authorization = `Bearer ${state.token}`;
    }
    const response = await fetch(path, { ...options, headers });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error || "Request failed");
    }
    return data;
}

async function uploadApi(path, formData) {
    const headers = {};
    if (state.token) {
        headers.Authorization = `Bearer ${state.token}`;
    }
    const response = await fetch(path, {
        method: "POST",
        headers,
        body: formData,
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error || "Upload failed");
    }
    return data;
}

signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    authMessage.textContent = "Creating account...";
    try {
        await api("/signup", {
            method: "POST",
            body: JSON.stringify({
                name: document.getElementById("signupName").value,
                email: document.getElementById("signupEmail").value,
                password: document.getElementById("signupPassword").value,
            }),
        });
        authMessage.textContent = "Account created. Now log in.";
        document.getElementById("loginEmail").value = document.getElementById("signupEmail").value;
        setAuthTab("login");
    } catch (error) {
        authMessage.textContent = error.message;
    }
});

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    authMessage.textContent = "Logging in...";
    try {
        const result = await api("/login", {
            method: "POST",
            body: JSON.stringify({
                email: document.getElementById("loginEmail").value,
                password: document.getElementById("loginPassword").value,
            }),
        });
        state.token = result.access_token;
        state.user = result.user;
        localStorage.setItem("parenting_ai_token", state.token);
        localStorage.setItem("parenting_ai_user", JSON.stringify(state.user));
        authMessage.textContent = `Welcome, ${result.user.name}.`;
        setAuthStatus();
    } catch (error) {
        authMessage.textContent = error.message;
    }
});

askForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const query = queryInput.value.trim();
    if (!query) return;
    if (!state.token) {
        authMessage.textContent = "Please log in first.";
        setAuthTab("login");
        return;
    }

    appendMessage("user", query);
    queryInput.value = "";
    latestResult.textContent = "Thinking...";

    try {
        const result = await api("/ask", {
            method: "POST",
            body: JSON.stringify({
                query,
                conversation_id: state.conversationId || null,
            }),
        });
        state.conversationId = result.conversation_id;
        localStorage.setItem("parenting_ai_conversation_id", state.conversationId);
        appendMessage("assistant", result.answer, result);
        latestResult.textContent = `${result.latency_ms} ms`;
    } catch (error) {
        appendMessage("assistant", `Error: ${error.message}`);
        latestResult.textContent = "Error";
    }
});

uploadForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!state.token) {
        uploadMessage.textContent = "Please log in before uploading.";
        setAuthTab("login");
        return;
    }
    const file = documentInput.files[0];
    if (!file) {
        uploadMessage.textContent = "Choose a PDF, DOCX, TXT, or CSV file.";
        return;
    }
    const formData = new FormData();
    formData.append("document", file);
    uploadMessage.textContent = "Uploading and rebuilding index...";
    try {
        const result = await uploadApi("/documents/upload", formData);
        uploadMessage.textContent = `${result.filename} added. ${result.documents_loaded} chunks indexed.`;
        latestResult.textContent = "Index updated";
        documentInput.value = "";
    } catch (error) {
        uploadMessage.textContent = error.message;
    }
});

document.querySelectorAll(".quick-prompt").forEach((button) => {
    button.addEventListener("click", () => {
        queryInput.value = button.dataset.prompt || button.textContent;
        queryInput.focus();
    });
});

document.querySelectorAll(".auth-tab").forEach((button) => {
    button.addEventListener("click", () => setAuthTab(button.dataset.authTab));
});

document.querySelectorAll("[data-open-auth]").forEach((button) => {
    button.addEventListener("click", () => setAuthTab(button.dataset.openAuth));
});

setAuthStatus();
setAuthTab("signup");