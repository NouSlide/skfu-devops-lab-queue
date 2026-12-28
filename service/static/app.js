"use strict";
function ticket(t, history) {
    const isCalled = t.state === "called";
    const text = history ? "Завершено в " + clock(t.finished_at) : "Запись в " + clock(t.created_at);
    let status = history ? '<span class="tag">Завершено</span>' : '<span class="tag wait">В очереди</span>';
    if (isCalled) status = '<div class="pair"><span class="tag">На защите</span><button class="alt" data-id="' + t.id + '">Завершить</button></div>';
    return '<div class="item"><span class="id">№ ' + t.id + '</span><div><b>' + esc(t.alias)
        + '</b> · ЛР ' + t.lab + '<small>' + text + '</small></div>' + status + '</div>';
}
function render(data) {
    byId("num0").textContent = data.active.filter(t => t.state === "waiting").length;
    byId("num1").textContent = data.stats?.completed_today ?? "—";
    byId("num2").textContent = data.stats?.completed_today ? duration(data.stats.avg_wait_seconds) : "—";
    replace("active", data.active.map(t => ticket(t, false)).join("") || '<p class="empty">Очередь пуста. Добавьте первый талон.</p>');
    replace("history", data.history.map(t => ticket(t, true)).join("") || '<p class="empty">Завершённых защит пока нет.</p>');
    byId("call").disabled = !data.active.length || data.active.some(t => t.state === "called");
}
byId("form").onsubmit = e => {
    e.preventDefault();
    act(byId("submit"), "/api/tickets", {alias:byId("alias").value, lab:Number(byId("lab").value)}, result => {
        byId("alias").value = "";
        return "Вы в очереди. Номер талона — " + result.id + ".";
    });
};
byId("call").onclick = e => act(e.currentTarget, "/api/call", undefined, r => "Вызван талон № " + r.id);
byId("active").onclick = e => {
    const id = e.target.dataset.id;
    if (id) act(e.target, "/api/tickets/" + id + "/complete", undefined, () => "Защита завершена.");
};
