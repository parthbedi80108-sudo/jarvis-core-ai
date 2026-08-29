/**
 * JARVIS v3.0 — Voice-Controlled AI Assistant
 * Wake word detection, continuous listening, orb state, voice feedback
 */

// ============================================================
// State
// ============================================================
let isListening = false;
let isAwake = false;
let isProcessing = false;
let recognition = null;
let ttsEnabled = true;

const WAKE_VARIANTS = ['hey jarvis', 'ok jarvis', 'jarvis'];

// ============================================================
// DOM Ready
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
    initBackground();
    startClock();
    startStatsPolling();
    loadCommands();

    document.getElementById('orb-container').addEventListener('click', toggleListening);

    const input = document.getElementById('command-input');
    if (input) {
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendTextCommand();
            }
        });
    }
});

// ============================================================
// Orb State
// ============================================================
function setOrbState(state) {
    const orb = document.getElementById('orb-container');
    const dot = document.getElementById('status-dot');
    const statusText = document.getElementById('status-text');
    if (!orb) return;

    orb.className = 'orb-container ' + state;
    if (dot) dot.className = 'status-dot ' + state;

    const messages = {
        idle: 'Click orb or press VOICE to start',
        active: 'Listening... say "Hey JARVIS"',
        thinking: 'Working on it...',
        speaking: 'Speaking...',
        error: 'Something went wrong. Try again.'
    };
    if (statusText) statusText.textContent = messages[state] || '';
}

// ============================================================
// Voice System
// ============================================================
function toggleListening() {
    if (isListening) {
        stopListening();
    } else {
        startListeningSystem();
    }
}

function startListeningSystem() {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        showResult('Speech recognition not supported. Use Chrome or Edge.');
        showToast('Use Chrome or Edge for voice.', 'error');
        return;
    }

    isListening = true;
    setOrbState('active');

    const listenBtn = document.getElementById('listen-btn');
    if (listenBtn) listenBtn.classList.add('listening-btn');
    const label = document.getElementById('listen-label');
    if (label) label.textContent = 'ON';

    showToast('Voice active. Say "Hey JARVIS".', 'success');
    addActivity('Voice system online', 'online');
    startRecognition();
}

function stopListening() {
    isListening = false;
    isAwake = false;
    setOrbState('idle');

    const listenBtn = document.getElementById('listen-btn');
    if (listenBtn) listenBtn.classList.remove('listening-btn');
    const label = document.getElementById('listen-label');
    if (label) label.textContent = 'VOICE';

    if (recognition) {
        try { recognition.abort(); } catch (e) {}
        recognition = null;
    }
    window.speechSynthesis.cancel();
}

// ============================================================
// Speech Recognition
// ============================================================
function startRecognition() {
    if (!isListening) return;

    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    recognition = new SR();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';

    recognition.onresult = (event) => {
        let final = '';
        let interim = '';

        for (let i = event.resultIndex; i < event.results.length; i++) {
            const t = event.results[i][0].transcript.toLowerCase().trim();
            if (event.results[i].isFinal) {
                final += t;
            } else {
                interim += t;
            }
        }

        if (!isAwake) {
            const check = (final || interim).toLowerCase();
            if (WAKE_VARIANTS.some(w => check.includes(w))) {
                isAwake = true;
                setOrbState('active');
                addActivity('Wake word detected', 'online');
                beep();
            }
        }

        if (isAwake && final) {
            showResult('You said: "' + final + '"');
            processCommand(final.trim());
        }
    };

    recognition.onerror = (e) => {
        if (e.error === 'no-speech' || e.error === 'aborted') {
            if (isListening && !isProcessing) setTimeout(startRecognition, 300);
            return;
        }
        if (isListening) setTimeout(startRecognition, 1000);
    };

    recognition.onend = () => {
        if (isListening && !isProcessing) setTimeout(startRecognition, 200);
    };

    try { recognition.start(); } catch (e) {}
}

// ============================================================
// Process Command (voice or text)
// ============================================================
async function processCommand(text) {
    isAwake = false;
    isProcessing = true;
    setOrbState('thinking');
    addActivity('Command: ' + text, 'online');

    try {
        const res = await fetch('/execute', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ command: text })
        });

        const data = await res.json();
        const reply = data.reply || 'No response.';

        showResult(reply);
        setOrbState('speaking');
        addActivity('Replied', 'online');
        await speakAndReturn(reply);

    } catch (err) {
        showResult('Connection failed. Is the server running?');
        setOrbState('error');
        addActivity('Connection failed', 'error');
    }

    isProcessing = false;
    if (isListening) setOrbState('active');
}

// ============================================================
// Text command (from input field)
// ============================================================
function sendTextCommand() {
    const input = document.getElementById('command-input');
    if (!input) return;
    const text = input.value.trim();
    if (!text) return;
    input.value = '';
    showResult('You: ' + text);
    processCommand(text);
}

// From quick buttons
function runCmd(text) {
    showResult('Running: ' + text);
    processCommand(text);
}

// ============================================================
// Display response
// ============================================================
function showResult(text) {
    const placeholder = document.getElementById('response-placeholder');
    const content = document.getElementById('response-content');

    if (placeholder) placeholder.style.display = 'none';
    if (!content) return;

    content.classList.remove('hidden');

    // Render markdown
    if (typeof marked !== 'undefined') {
        try { content.innerHTML = marked.parse(text); } catch (e) { content.textContent = text; }
    } else {
        content.textContent = text;
    }

    // Scroll to bottom
    content.scrollTop = content.scrollHeight;
}

// ============================================================
// TTS
// ============================================================
function speakAndReturn(text) {
    return new Promise((resolve) => {
        if (!ttsEnabled || !('speechSynthesis' in window)) {
            setTimeout(resolve, 300);
            return;
        }
        window.speechSynthesis.cancel();

        const clean = text
            .replace(/```[\s\S]*?```/g, 'code block.')
            .replace(/`([^`]+)`/g, '$1')
            .replace(/\*\*([^*]+)\*\*/g, '$1')
            .replace(/\*([^*]+)\*/g, '$1')
            .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
            .replace(/#{1,6}\s/g, '')
            .replace(/[-*_~>]/g, '')
            .replace(/\n+/g, '. ')
            .trim();

        const u = new SpeechSynthesisUtterance(clean);
        u.rate = 1.05;
        u.pitch = 0.9;
        u.onend = resolve;
        u.onerror = resolve;
        window.speechSynthesis.speak(u);
        setTimeout(resolve, Math.max(clean.length * 60, 5000));
    });
}

function beep() {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance('Yeah?');
    u.rate = 1.1;
    u.pitch = 0.9;
    window.speechSynthesis.speak(u);
}

// ============================================================
// UI Helpers
// ============================================================
function showToast(message, type) {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = 'toast ' + (type || 'info');
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function addActivity(text, type) {
    const log = document.getElementById('activity-log');
    if (!log) return;
    const item = document.createElement('div');
    item.className = 'activity-item';
    item.innerHTML = '<span class="activity-dot ' + (type || '') + '"></span><span>' + escapeHtml(text) + '</span>';
    log.insertBefore(item, log.firstChild);
    while (log.children.length > 20) log.removeChild(log.lastChild);
}

function escapeHtml(text) {
    const d = document.createElement('div');
    d.textContent = text;
    return d.innerHTML;
}

// ============================================================
// Clock
// ============================================================
function startClock() {
    function update() {
        const now = new Date();
        const h = String(now.getHours()).padStart(2, '0');
        const m = String(now.getMinutes()).padStart(2, '0');
        const s = String(now.getSeconds()).padStart(2, '0');
        const el = document.getElementById('hud-time');
        if (el) el.textContent = h + ':' + m + ':' + s;
    }
    update();
    setInterval(update, 1000);
}

// ============================================================
// Stats
// ============================================================
function startStatsPolling() {
    refreshStats();
    setInterval(refreshStats, 5000);
}

async function refreshStats() {
    try {
        const res = await fetch('/stats');
        const data = await res.json();
        setText('hud-cpu', 'CPU ' + data.cpu_percent + '%');
        setText('hud-ram', 'RAM ' + data.ram_percent + '%');
    } catch (e) {}
}

async function loadCommands() {
    try {
        const res = await fetch('/commands');
        const cmds = await res.json();
        const body = document.getElementById('commands-modal-body');
        if (!body) return;
        body.innerHTML = cmds.map(cmd =>
            '<div class="cmd-row" onclick="runCmd(\'/' + cmd.name + '\'); hideAllCommands();">' +
            '<span class="cmd-name">/' + cmd.name + '</span>' +
            '<span class="cmd-desc">' + cmd.description + '</span>' +
            (cmd.examples[0] ? '<span class="cmd-example">' + cmd.examples[0] + '</span>' : '') +
            '</div>'
        ).join('');
        setText('hud-model', 'MODEL llama3.2');
    } catch (e) {}
}

function setText(id, text) {
    const el = document.getElementById(id);
    if (el) el.textContent = text;
}

function showAllCommands() {
    const el = document.getElementById('commands-overlay');
    if (el) el.classList.remove('hidden');
}

function hideAllCommands() {
    const el = document.getElementById('commands-overlay');
    if (el) el.classList.add('hidden');
}

// ============================================================
// Background Canvas
// ============================================================
function initBackground() {
    const canvas = document.getElementById('bg-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let w, h, particles = [];
    const COUNT = 40, DIST = 140;

    function resize() { w = canvas.width = window.innerWidth; h = canvas.height = window.innerHeight; }

    function createParticles() {
        particles = [];
        for (let i = 0; i < COUNT; i++) {
            particles.push({
                x: Math.random() * w, y: Math.random() * h,
                vx: (Math.random() - 0.5) * 0.3, vy: (Math.random() - 0.5) * 0.3,
                size: Math.random() * 1.5 + 0.5,
            });
        }
    }

    function drawGrid() {
        ctx.strokeStyle = 'rgba(0, 229, 255, 0.02)';
        ctx.lineWidth = 0.5;
        for (let x = 0; x < w; x += 60) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
        for (let y = 0; y < h; y += 60) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }
    }

    function animate() {
        ctx.clearRect(0, 0, w, h);
        drawGrid();
        particles.forEach((p, i) => {
            p.x += p.vx; p.y += p.vy;
            if (p.x < 0 || p.x > w) p.vx *= -1;
            if (p.y < 0 || p.y > h) p.vy *= -1;
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
            ctx.fillStyle = 'rgba(0, 229, 255, 0.15)';
            ctx.fill();
            for (let j = i + 1; j < particles.length; j++) {
                const dx = p.x - particles[j].x, dy = p.y - particles[j].y;
                const d = Math.sqrt(dx * dx + dy * dy);
                if (d < DIST) {
                    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(particles[j].x, particles[j].y);
                    ctx.strokeStyle = 'rgba(0, 229, 255, ' + (0.04 * (1 - d / DIST)) + ')';
                    ctx.lineWidth = 0.5; ctx.stroke();
                }
            }
        });
        requestAnimationFrame(animate);
    }

    resize(); createParticles(); animate();
    window.addEventListener('resize', () => { resize(); createParticles(); });
}
