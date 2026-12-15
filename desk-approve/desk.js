"use strict";
const el = id => document.getElementById(id);
const primary = el("primary");
const reset = el("reset");
const value = el("value");
const statusLine = el("status");
window.addEventListener("hashchange", () => {
    if (location.hash.startsWith("#pair=")) location.reload();
});
const pairing = location.hash.startsWith("#pair=");
const token = location.hash.slice(6);
if (location.hash) history.replaceState(null, "", "/");
el("host").textContent = location.host;

const decode = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));
const encode = data => btoa(String.fromCharCode(...new Uint8Array(data)))
    .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

async function post(path, body) {
    const response = await fetch(path, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body), credentials: "omit", redirect: "error",
        signal: AbortSignal.timeout(5000)
    });
    if (!response.ok) throw new Error("Request expired or missing");
    return response.json();
}

function show(title, detail, text, button, action) {
    el("title").textContent = title;
    el("detail").textContent = detail;
    value.textContent = text;
    value.hidden = !text;
    statusLine.textContent = "";
    primary.hidden = !button;
    primary.textContent = button;
    primary.disabled = false;
    reset.hidden = pairing || !button;
    primary.onclick = async () => {
        primary.disabled = reset.disabled = true;
        statusLine.textContent = "Waiting for verification…";
        try {
            await action();
        } catch (error) {
            statusLine.textContent = error.name === "NotAllowedError"
                ? "Verification cancelled or unavailable. Check your passkey and try again."
                : "No matching request. Check Tailscale, the code and the time limit.";
            primary.disabled = false;
        } finally {
            reset.disabled = false;
        }
    };
}

async function verify(request, automatic = false) {
    const {publicKey: options, code} = request;
    const challenge = options.challenge;
    options.challenge = decode(challenge);
    if (pairing) {
        options.user.id = decode(options.user.id);
    } else {
        for (const entry of options.allowCredentials) entry.id = decode(entry.id);
    }
    let key;
    try {
        key = pairing ? await navigator.credentials.create({publicKey: options})
                      : await navigator.credentials.get({publicKey: options});
    } catch (error) {
        if (!pairing) await post("/cancel", {code, challenge}).catch(() => {});
        throw error;
    }
    const response = {};
    for (const field of ["clientDataJSON", "authenticatorData", "signature", "userHandle", "attestationObject"]) {
        if (key.response[field]) response[field] = encode(key.response[field]);
    }
    const credential = {id:key.id, rawId:encode(key.rawId), type:key.type, response};
    await post("/approve", {code, challenge, credential});
    if (pairing) {
        const digest = await crypto.subtle.digest("SHA-256", key.response.attestationObject);
        value.className = "digest";
        show("Compare fingerprints", "Compare all 64 characters with the PC before confirming there.",
             Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join(""), "", null);
    } else {
        show("Response sent", "Check the result on your PC. Lock the desktop again before disconnecting.",
             "", "Start another request", automatic ? screenStatus : fresh);
        reset.hidden = true;
    }
}

async function check(code) {
    const request = await post("/request", {code});
    if (request.code !== code || request.host !== location.hostname) throw new Error();
    const account = request.user + " on " + request.host.split(".")[0];
    if (pairing && request.action === "register") {
        show("Create a passkey", account + ". Continue only if you started setup at this computer.",
             "", "Create passkey", () => verify(request));
        return;
    }
    const title = {"omarchy-login":"Sign in to the PC?", "omarchy-lock-password":"Unlock the desktop?"}[request.action];
    if (pairing || !title) throw new Error();
    show(title, account + ". Confirm the code matches the one you entered.", "phone" + code,
         "Approve with passkey", () => verify(request));
}

async function screenStatus() {
    const state = await post("/screen", {});
    if (state.manual) return fresh();
    if (state.error === "identity") {
        show("Check your Tailscale account", "Use the same Tailscale account as the PC, or choose manual entry.",
             "", "Try again", screenStatus);
    } else if (!state.action) {
        show("No screen waiting", "Lock the desktop or wait for the login screen, then check again.",
             "", "Check again", screenStatus);
    } else {
        const title = state.action === "omarchy-login" ? "Sign in to the PC?" : "Unlock the desktop?";
        show(title, "Anyone at this PC will be able to use it. Approve only if the area is secure.",
             "", "Approve with passkey", async () => {
                 const request = await post("/start", {action: state.action});
                 if (request.error === "busy") {
                     statusLine.textContent = "The PC is busy. Wait for any previous attempt to finish, then try again.";
                     primary.disabled = false;
                     return;
                 }
                 if (request.action !== state.action || request.host !== location.hostname) {
                     await screenStatus();
                     return;
                 }
                 await verify(request, true);
             });
    }
    reset.textContent = "Enter a code instead";
    reset.onclick = fresh;
}

function fresh() {
    reset.textContent = "New code";
    reset.onclick = fresh;
    let n;
    do { n = crypto.getRandomValues(new Uint32Array(1))[0]; } while (n >= 4200000000);
    const code = String(n % 100000000).padStart(8, "0");
    show("Connect to your PC", "Type the entire code in the PC password field, then press Enter. Check the request within 30 seconds.",
         "phone" + code, "Check request", () => check(code));
}
reset.onclick = fresh;
if (!window.PublicKeyCredential || window.top !== window || !window.isSecureContext) {
    show("Open in Chrome", "Use an external browser with passkey support on your phone.", "", "", null);
} else if (pairing) {
    show("Pair this device", "Use the setup link only while you are at the PC.", "", "Check setup", () => check(token));
} else if (document.body.dataset.setup === "pending") {
    show("Pair your phone first",
         "On your PC, open a terminal in the setup repository and run the command below. Scan the private QR code in Chrome to create your passkey.",
         "./install-desk-approve.sh --pair", "Refresh after pairing", () => location.reload());
    value.className = "digest";
    reset.hidden = true;
} else {
    screenStatus().catch(() => {
        show("PC unavailable", "Check your Tailscale connection and try again.", "", "Retry", screenStatus);
    });
}
