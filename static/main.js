const btn = document.getElementById("genBtn");
const input = document.getElementById("userInput");
const result = document.getElementById("result");
const statusEl = document.getElementById("status");

btn.addEventListener("click", async () => {
  const userText = input.value.trim();
  if (!userText) {
    input.focus();
    return;
  }
  setStatus("生成中…");
  btn.disabled = true;
  try {
    const res = await fetch("/plan_trip", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_input: userText, use_llm: true }),
    });
    if (!res.ok) throw new Error(`请求失败：${res.status}`);
    const data = await res.json();
    renderItinerary(data);
    setStatus("完成");
  } catch (err) {
    console.error(err);
    result.innerHTML = `<p style="color:#f87171;">生成失败：${err.message}</p>`;
    setStatus("发生错误");
  } finally {
    btn.disabled = false;
  }
});

function renderItinerary(data) {
  const { days = [], estimated_total_cost_yen, notes } = data;
  if (!days.length) {
    result.innerHTML = "<p style='color:#9ca3af;'>未生成行程，请检查输入。</p>";
    return;
  }

  const dayCards = days
    .map(
      (day) => `
      <div class="day-card">
        <div class="day-header">
          <div>Day ${day.day_index} · ${day.base_city}</div>
          <div style="color:#7cf7c5;">${day.summary || ""}</div>
        </div>
        ${renderSegments(day.train_segments)}
        ${renderActivities("上午", day.morning)}
        ${renderActivities("下午", day.afternoon)}
        ${renderActivities("晚上", day.evening)}
      </div>
    `
    )
    .join("");

  result.innerHTML = `
    <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
      <span class="pill">预估总费用：约 ${estimated_total_cost_yen} 日元</span>
      <span class="pill">天数：${days.length}</span>
    </div>
    <div class="days">${dayCards}</div>
    <div class="notes"><strong>Notes：</strong>${notes || "—"}</div>
  `;
}

function renderSegments(segments) {
  if (!segments || !segments.length) return "";
  return `
    <div class="section-title">电车移动</div>
    <ul>
      ${segments
        .map(
          (s) =>
            `<li>${s.depart_station} → ${s.arrive_station} ｜ ${s.line_name} ｜ ${s.approx_time}</li>`
        )
        .join("")}
    </ul>
  `;
}

function renderActivities(title, acts) {
  if (!acts || !acts.length) return "";
  return `
    <div class="section-title">${title}</div>
    <ul>
      ${acts.map((a) => `<li>${a}</li>`).join("")}
    </ul>
  `;
}

function setStatus(text) {
  statusEl.textContent = text || "";
}
