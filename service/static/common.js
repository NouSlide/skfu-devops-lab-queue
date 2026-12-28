"use strict";
const byId = id => document.getElementById(id);
const esc = value => String(value).replace(/[&<>"']/g, ch =>
    ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[ch]));
const clock = value => new Date(value).toLocaleTimeString("ru-RU");
const duration = sec => sec < 60 ? sec + " с" : Math.floor(sec/60) + " мин " + sec%60 + " с";
function replace(id, html) {
    const node = byId(id);
    if (node.dataset.last !== html) {
        node.innerHTML = html;
        node.dataset.last = html;
    }
}
async function request(path, options = {}) {
    const r = await fetch(path, {cache:"no-store", signal:AbortSignal.timeout(7000), ...options});
    const body = await r.json();
    if (!r.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Проверьте поля формы.");
    return body;
}
let lastRefresh = 0;
async function refresh() {
    const seq = ++lastRefresh;
    try {
        const [health, data] = await Promise.all([request("/health"),request("/api/state")]);
        if (seq !== lastRefresh) return;
        byId("version").textContent = "Версия API · " + health.version;
        byId("stamp").textContent = "Данные на " + clock(Date.now());
        const age = data.worker_age;
        byId("worker").textContent = age < 0 ? "Worker · ждём первый цикл" : "Worker · " + duration(age) + " назад";
        byId("worker").className = age < 0 || age > 30 ? "tag wait" : "tag";
        render(data);
        byId("issue").hidden = true;
    } catch (e) {
        if (seq !== lastRefresh) return;
        byId("issue").textContent = "Обновление не удалось. На экране могут быть старые данные. " + e.message;
        byId("issue").hidden = false;
        byId("worker").textContent = "Worker · нет данных";
        byId("worker").className = "tag bad";
    }
}
let timer;
async function act(button, url, data, message) {
    if (button.disabled) return;
    button.disabled = true;
    const note = byId("notice");
    clearTimeout(timer);
    try {
        const result = await request(url, {method:"POST",
            headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)});
        note.className = "";
        note.textContent = message(result);
    } catch (e) {
        note.className = "bad";
        note.textContent = e.message;
    } finally {
        note.hidden = false;
        timer = setTimeout(() => { note.hidden = true; }, 5500);
        button.disabled = false;
        await refresh();
    }
}
window.addEventListener("DOMContentLoaded", () => {
    async function poll() {
        if (!document.hidden) await refresh();
        setTimeout(poll, 3000);
    }
    poll();
    document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
});
