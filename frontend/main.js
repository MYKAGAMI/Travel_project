const API_BASE = "http://127.0.0.1:8000";
const API_ENDPOINT = `${API_BASE}/travel/plan`; // 前後端分端口时使用完整 URL
const AUTH_BASE = `${API_BASE}/auth`;
const REGEN_ENDPOINT = `${API_BASE}/travel/regenerate_day`;
const USE_MOCK_ONLY = false; // ないときは true にして UI を確認、接続時は false へ
const FALLBACK_TO_MOCK_ON_ERROR = true;
const TOKEN_KEY = "ttai_token";
const EMAIL_KEY = "ttai_email";

const MOCK_RESPONSE = {
  days: [
    {
      day_index: 1,
      base_city: "京都",
      summary: "東京から新幹線で移動し、到着後は東山エリアをゆったり散策。",
      train_segments: ["東京 → 京都（東海道新幹線 のぞみ 約2時間15分）"],
      morning: ["東京駅から新幹線で移動", "京都駅周辺で軽めのランチ"],
      afternoon: ["清水寺・二年坂を散歩", "祇園でお土産探し"],
      evening: ["鴨川沿いで夕食（和食/居酒屋）"],
    },
    {
      day_index: 2,
      base_city: "大阪",
      summary: "京都から大阪へ移動し、食べ歩きと夜景を満喫。",
      train_segments: ["京都 → 大阪（JR 新快速 約30分）"],
      morning: ["ホテル周辺で朝食", "阪急河原町周辺でカフェ"],
      afternoon: ["JRで大阪へ移動", "心斎橋・道頓堀で食べ歩き"],
      evening: ["梅田スカイビル夜景 or 中之島散歩"],
    },
    {
      day_index: 3,
      base_city: "奈良",
      summary: "大阪から日帰りで奈良へ。鹿と古都を楽しむショートトリップ。",
      train_segments: ["大阪 → 奈良（JR 大和路快速 約45分）", "奈良 → 大阪（復路 約45分）"],
      morning: ["近鉄奈良駅周辺で散策", "東大寺・奈良公園"],
      afternoon: ["ならまちで昼食とカフェ", "春日大社周辺を散策"],
      evening: ["大阪へ戻り新幹線/飛行機の時間に合わせて移動"],
    },
  ],
  estimated_total_cost_yen: 85000,
  notes: "モックデータです。実際の時刻・料金は公式サイトでご確認ください。",
};

const form = document.getElementById("plan-form");
const userInputEl = document.getElementById("user-input");
const submitBtn = document.getElementById("submit-btn");
const statusEl = document.getElementById("status-text");
const resultList = document.getElementById("result-list");
const totalCostEl = document.getElementById("total-cost");
const notesEl = document.getElementById("notes");
const tripTypeText = document.getElementById("trip-type-text");
const tripTypeButtons = document.querySelectorAll(".trip-type-btn");
const focusButtons = document.querySelectorAll("[data-focus-input]");
const authModal = document.getElementById("auth-modal");
const openAuthBtn = document.getElementById("open-auth");
const authCloseBtn = document.getElementById("auth-close");
const authEmailEl = document.getElementById("auth-email");
const authPasswordEl = document.getElementById("auth-password");
const authStatusEl = document.getElementById("auth-status");
const loginSubmitBtn = document.getElementById("login-submit");
const registerSubmitBtn = document.getElementById("register-submit");
const userChip = document.getElementById("user-chip");
const userEmailEl = document.getElementById("user-email");
const logoutBtn = document.getElementById("logout-btn");
const saveBtn = document.getElementById("save-btn");
const saveTitleEl = document.getElementById("save-title");
const saveStatusEl = document.getElementById("save-status");
const shareLinkEl = document.getElementById("share-link");
const refreshTripsBtn = document.getElementById("refresh-trips");
const myTripListEl = document.getElementById("my-trip-list");
const railPassContent = document.getElementById("rail-pass-content");
const regenModal = document.getElementById("regen-modal");
const regenCloseBtn = document.getElementById("regen-close");
const regenInputEl = document.getElementById("regen-input");
const regenStatusEl = document.getElementById("regen-status");
const regenSubmitBtn = document.getElementById("regen-submit");

let currentPlan = null;
let currentRegenDay = null;

const TRIP_TYPE_HINT = {
  short: "週末1〜2泊なら、移動は最小限に。例）東京→箱根→鎌倉、夕方は移動少なめでカフェ休憩。",
  youth: "青春18きっぷなら在来線でのんびり。例）名古屋→米原→敦賀→福井、途中下車のリクエストもOK。",
  family: "家族旅は乗り換え少なめと温泉重視。例）新大阪まで新幹線→城崎温泉で1泊→帰路に神戸立ち寄り。",
  railfan: "ローカル線巡りなら車窓重視。例）富山地鉄、叡山電鉄、江ノ電など「乗りたい路線」を具体的に。",
  business: "出張ついでなら時間指定を。例）名古屋で午前仕事、午後は犬山城観光→夕方に中部空港へ。",
};

const DEFAULT_NOTE = "まだ結果がありません。旅の希望を入力して「AIにプランを作成してもらう」を押してください。";

// 浅いスクロールアニメーション
const fadeObserver = new IntersectionObserver(
  (entries, obs) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("in-view");
        obs.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.15 }
);

focusButtons.forEach((btn) => {
  btn.addEventListener("click", (e) => {
    e.preventDefault();
    userInputEl.focus();
    userInputEl.scrollIntoView({ behavior: "smooth", block: "center" });
  });
});

tripTypeButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    tripTypeButtons.forEach((b) => b.classList.remove("border-brand/60", "bg-brand/20"));
    btn.classList.add("border-brand/60", "bg-brand/20");
    const type = btn.dataset.type;
    tripTypeText.textContent = TRIP_TYPE_HINT[type] || "タイプを選ぶとおすすめの入力例が表示されます。";
  });
});

resultList?.addEventListener("click", (e) => {
  const target = e.target;
  if (target && target.classList.contains("regenerate-btn")) {
    const day = Number(target.dataset.day);
    if (Number.isInteger(day)) {
      currentRegenDay = day;
      toggleRegenModal(true);
    }
  }
});

openAuthBtn?.addEventListener("click", () => toggleAuthModal(true));
authCloseBtn?.addEventListener("click", () => toggleAuthModal(false));
logoutBtn?.addEventListener("click", () => {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(EMAIL_KEY);
  updateAuthUI(null);
});

loginSubmitBtn?.addEventListener("click", () => handleAuth("login"));
registerSubmitBtn?.addEventListener("click", () => handleAuth("register"));
saveBtn?.addEventListener("click", () => handleSaveTrip());
refreshTripsBtn?.addEventListener("click", () => loadMyTrips());
regenCloseBtn?.addEventListener("click", () => toggleRegenModal(false));
regenSubmitBtn?.addEventListener("click", () => handleRegenerateDay());

initAuthFromStorage();
document.querySelectorAll("[data-animate]").forEach((el) => fadeObserver.observe(el));

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = userInputEl.value.trim();
  if (!text) {
    statusEl.textContent = "入力を追加してください。";
    userInputEl.focus();
    return;
  }
  setLoading(true);
  statusEl.textContent = "生成中…";

  if (USE_MOCK_ONLY) {
    renderResult(MOCK_RESPONSE);
    statusEl.textContent = "モックデータを表示中";
    setLoading(false);
    return;
  }

  try {
    const res = await fetch(API_ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_input: text, lang: "ja" }),
    });

    if (!res.ok) {
      throw new Error(`リクエストに失敗しました (${res.status})`);
    }

    const data = await res.json();
    renderResult(data);
    renderRailPass(data.rail_pass_advice);
    statusEl.textContent = "完成しました";
    currentPlan = data;
  } catch (err) {
    console.error(err);
    if (FALLBACK_TO_MOCK_ON_ERROR) {
      renderResult(MOCK_RESPONSE);
      renderRailPass(null);
      statusEl.textContent = "モックデータを表示中（APIに接続できませんでした）";
    } else {
      statusEl.textContent = "エラーが発生しました";
      resultList.innerHTML = `<div class="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-100">生成に失敗しました。ネットワークとAPI設定を確認してください。</div>`;
      totalCostEl.textContent = "旅の合計目安：—";
      notesEl.textContent = DEFAULT_NOTE;
    }
  } finally {
    setLoading(false);
  }
});

function setLoading(isLoading) {
  submitBtn.disabled = isLoading;
  submitBtn.textContent = isLoading ? "生成中…" : "AIにプランを作成してもらう";
}

function renderResult(data) {
  const { days = [], estimated_total_cost_yen, notes } = data || {};
  if (!days.length) {
    resultList.innerHTML = `<div class="rounded-xl border border-white/10 bg-slate-900/70 px-4 py-3 text-sm text-slate-300">${DEFAULT_NOTE}</div>`;
    totalCostEl.textContent = "旅の合計目安：—";
    notesEl.textContent = "";
    currentPlan = null;
    renderRailPass(null);
    return;
  }

  totalCostEl.textContent = `旅の合計目安：¥${estimated_total_cost_yen?.toLocaleString?.("ja-JP") ?? "—"}〜`;

  const dayCards = days
    .map((day) => {
      const segments = Array.isArray(day.train_segments) ? formatSegments(day.train_segments) : [];
      const morning = renderList(day.morning, "午前");
      const afternoon = renderList(day.afternoon, "午後");
      const evening = renderList(day.evening, "夜");
      const dayIndex = day.day_index ?? "?";

      return `
        <article class="rounded-2xl border border-white/10 bg-white/5 p-5 shadow-lg shadow-black/30 relative">
          <button class="absolute right-3 top-3 text-xs text-slate-300 hover:text-white regenerate-btn" data-day="${dayIndex}">この日を調整</button>
          <div class="flex items-start justify-between gap-3">
            <div>
              <p class="text-xs text-slate-400">Day ${dayIndex}</p>
              <h3 class="text-lg font-semibold text-white">${day.base_city || "—"}</h3>
            </div>
            <span class="rounded-full bg-brand/15 px-3 py-1 text-xs font-semibold text-brand">${day.summary || "電車旅プラン"}</span>
          </div>
          ${segments.length ? `<div class="mt-3 text-sm text-slate-200"><p class="text-xs text-slate-400">電車移動</p><ul class="mt-1 space-y-1">${segments
            .map((s) => `<li>・${s}</li>`)
            .join("")}</ul></div>` : ""}
          ${morning}
          ${afternoon}
          ${evening}
        </article>
      `;
    })
    .join("");

  resultList.innerHTML = dayCards;
  notesEl.textContent = notes || "実際の時刻表・料金は公式サイトでご確認ください。";
  currentPlan = data;
  renderRailPass(data.rail_pass_advice);
}

function renderList(items, title) {
  if (!items || !items.length) return "";
  return `
    <div class="mt-3 text-sm text-slate-200">
      <p class="text-xs text-slate-400">${title}</p>
      <ul class="mt-1 space-y-1">
        ${items.map((a) => `<li>・${a}</li>`).join("")}
      </ul>
    </div>
  `;
}

function formatSegments(segments) {
  return segments.map((seg) => {
    if (typeof seg === "string") return seg;
    const { depart_station, arrive_station, line_name, approx_time } = seg ?? {};
    return [depart_station, arrive_station].filter(Boolean).join(" → ") + (line_name ? `（${line_name}${approx_time ? ` ${approx_time}` : ""}）` : "");
  });
}

function toggleAuthModal(show) {
  if (!authModal) return;
  if (show) {
    authModal.classList.remove("hidden");
    authModal.classList.add("flex");
    setAuthStatus("");
    authEmailEl?.focus();
  } else {
    authModal.classList.add("hidden");
    authModal.classList.remove("flex");
  }
}

function setAuthStatus(text, isError) {
  if (!authStatusEl) return;
  authStatusEl.textContent = text || "";
  authStatusEl.classList.toggle("text-red-300", !!isError);
  authStatusEl.classList.toggle("text-slate-400", !isError);
}

function toggleRegenModal(show) {
  if (!regenModal) return;
  if (show) {
    regenModal.classList.remove("hidden");
    regenModal.classList.add("flex");
    setRegenStatus("");
    regenInputEl?.focus();
  } else {
    regenModal.classList.add("hidden");
    regenModal.classList.remove("flex");
  }
}

function setRegenStatus(text, isError) {
  if (!regenStatusEl) return;
  regenStatusEl.textContent = text || "";
  regenStatusEl.classList.toggle("text-red-300", !!isError);
  regenStatusEl.classList.toggle("text-slate-400", !isError);
}

async function handleAuth(mode) {
  const email = authEmailEl?.value.trim();
  const password = authPasswordEl?.value.trim();
  if (!email || !password) {
    setAuthStatus("メールとパスワードを入力してください", true);
    return;
  }

  setAuthStatus("処理中…");
  try {
    if (mode === "register") {
      await authRequest("/register", { email, password });
    }
    const data = await authRequest("/login", { email, password });
    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem(EMAIL_KEY, email);
    await refreshUser();
    setAuthStatus("完了しました");
    toggleAuthModal(false);
  } catch (err) {
    console.error(err);
    setAuthStatus(err.message || "認証に失敗しました", true);
  }
}

async function authRequest(path, body) {
  const res = await fetch(`${AUTH_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch (e) {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json();
}

async function fetchCurrentUser(token) {
  const res = await fetch(`${AUTH_BASE}/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("認証が失効しました");
  return res.json();
}

async function refreshUser() {
  const token = localStorage.getItem(TOKEN_KEY);
  if (!token) {
    updateAuthUI(null);
    return;
  }
  try {
    const user = await fetchCurrentUser(token);
    updateAuthUI(user);
  } catch (err) {
    console.error(err);
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(EMAIL_KEY);
    updateAuthUI(null);
  }
}

function updateAuthUI(user) {
  if (user && user.email) {
    userChip?.classList.remove("hidden");
    userChip?.classList.add("flex");
    if (userEmailEl) userEmailEl.textContent = user.email;
    openAuthBtn?.classList.add("hidden");
  } else {
    userChip?.classList.add("hidden");
    userChip?.classList.remove("flex");
    if (userEmailEl) userEmailEl.textContent = "";
    openAuthBtn?.classList.remove("hidden");
  }
}

function initAuthFromStorage() {
  const token = localStorage.getItem(TOKEN_KEY);
  const email = localStorage.getItem(EMAIL_KEY);
  if (token && email) {
    updateAuthUI({ email });
    refreshUser();
  } else {
    updateAuthUI(null);
  }
}

async function handleRegenerateDay() {
  if (!currentPlan || !currentPlan.days || !currentPlan.days.length) {
    setRegenStatus("先に旅程を生成してください", true);
    return;
  }
  if (!currentRegenDay) {
    setRegenStatus("日付が取得できませんでした", true);
    return;
  }
  const instruction = regenInputEl?.value.trim();
  if (!instruction) {
    setRegenStatus("要望を入力してください", true);
    return;
  }
  setRegenStatus("再生成中…");
  try {
    const res = await fetch(REGEN_ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        trip_json: currentPlan,
        day_index: currentRegenDay,
        user_instruction: instruction,
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    renderResult(data);
    renderRailPass(data.rail_pass_advice);
    currentPlan = data;
    setRegenStatus("完了しました");
    toggleRegenModal(false);
  } catch (err) {
    console.error(err);
    setRegenStatus(err.message || "再生成に失敗しました", true);
  }
}

async function handleSaveTrip() {
  if (!currentPlan || !currentPlan.days || !currentPlan.days.length) {
    setSaveStatus("まず旅程を生成してください", true);
    return;
  }
  const token = localStorage.getItem(TOKEN_KEY);
  if (!token) {
    setSaveStatus("保存するにはログインしてください", true);
    toggleAuthModal(true);
    return;
  }
  const title = saveTitleEl?.value.trim() || "未命名プラン";
  const body = {
    title,
    trip_json: currentPlan,
    origin: currentPlan.days?.[0]?.base_city || null,
    destinations: Array.from(new Set((currentPlan.days || []).map((d) => d.base_city).filter(Boolean))).join(","),
    total_cost_yen: currentPlan.estimated_total_cost_yen || null,
  };
  setSaveStatus("保存中…");
  try {
    const res = await fetch(`${API_BASE}/trips`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      const msg = await res.text();
      throw new Error(msg || `HTTP ${res.status}`);
    }
    const data = await res.json();
    const link = `${API_BASE}/trips/${data.share_id}`;
    if (shareLinkEl) {
      shareLinkEl.textContent = `共有リンク：${link}`;
      shareLinkEl.classList.remove("hidden");
      shareLinkEl.onclick = () => {
        navigator.clipboard?.writeText(link).catch(() => {});
      };
    }
    setSaveStatus("保存しました。共有リンクをコピーできます。");
    loadMyTrips();
  } catch (err) {
    console.error(err);
    setSaveStatus(err.message || "保存に失敗しました", true);
  }
}

async function loadMyTrips() {
  const token = localStorage.getItem(TOKEN_KEY);
  if (!token) {
    if (myTripListEl) myTripListEl.innerHTML = `<p class="text-slate-400">ログインすると保存済みの旅程が表示されます。</p>`;
    return;
  }
  if (myTripListEl) myTripListEl.innerHTML = `<p class="text-slate-400">読み込み中…</p>`;
  try {
    const res = await fetch(`${API_BASE}/me/trips`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const trips = await res.json();
    if (!trips.length) {
      if (myTripListEl) myTripListEl.innerHTML = `<p class="text-slate-400">まだ保存された旅程がありません。</p>`;
      return;
    }
    const cards = trips
      .map(
        (t) => `
          <div class="rounded-xl border border-white/10 bg-white/5 p-3">
            <div class="flex items-center justify-between">
              <div class="font-semibold text-white">${t.title || "未命名プラン"}</div>
              <span class="text-xs text-slate-400">${new Date(t.created_at).toLocaleString("ja-JP")}</span>
            </div>
            <div class="text-xs text-slate-400 mt-1">${t.origin || ""} → ${t.destinations || ""}</div>
            <div class="text-xs text-brand truncate">共有リンク: ${API_BASE}/trips/${t.share_id}</div>
          </div>
        `
      )
      .join("");
    if (myTripListEl) myTripListEl.innerHTML = cards;
  } catch (err) {
    console.error(err);
    if (myTripListEl) myTripListEl.innerHTML = `<p class="text-red-300 text-sm">旅程の取得に失敗しました</p>`;
  }
}

function setSaveStatus(text, isError) {
  if (!saveStatusEl) return;
  saveStatusEl.textContent = text || "";
  saveStatusEl.classList.toggle("text-red-300", !!isError);
  saveStatusEl.classList.toggle("text-slate-400", !isError);
}

function renderRailPass(advice) {
  if (!railPassContent) return;
  if (!advice) {
    railPassContent.textContent = "旅程を生成するとおすすめのパスと費用目安が表示されます。";
    return;
  }
  const { recommended_pass_name, estimated_transport_cost_without_pass, estimated_pass_price, comment } = advice;
  railPassContent.innerHTML = `
    <div class="flex flex-wrap items-center gap-2">
      <span class="rounded-full bg-brand/15 px-3 py-1 text-xs font-bold text-brand">${recommended_pass_name || "パス情報"}</span>
      <span class="text-xs text-slate-300">交通費目安: ¥${estimated_transport_cost_without_pass?.toLocaleString?.("ja-JP") ?? "—"}</span>
      <span class="text-xs text-slate-300">パス価格: ¥${estimated_pass_price?.toLocaleString?.("ja-JP") ?? "—"}</span>
    </div>
    <p class="mt-1 text-sm text-slate-200">${comment || ""}</p>
  `;
}

// 初期メッセージ
renderResult({});
