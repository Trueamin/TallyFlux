"use strict";

const $ = id => document.getElementById(id);
const root = document.documentElement;
const sample = window.sampleLedger;
const local = {
  read(key) { try { return localStorage.getItem("tallyflux." + key); } catch { return null; } },
  write(key, value) { try { localStorage.setItem("tallyflux." + key, value); } catch {} }
};
let fa = local.read("lang") === "fa";
let token = sample ? "preview" : sessionStorage.getItem("tallyflux") || "";
let theme = local.read("theme") || "matrix";
let day = new Date(Date.now() + 12600000).toISOString().slice(0, 10);
let month = day.slice(0, 7);
let page = "overview", rows = [], limits = {}, requestId = 0, timer;
const t = (en, ir) => fa ? ir : en;
const escapeText = text => String(text).replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[c]));
const digits = s => fa ? String(s).replace(/\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]) : String(s);
const number = n => n.toLocaleString(t("en-US", "fa-IR"));
const unit = () => t("tomans", "تومان");
const money = n => `<bdi>${number(n)} ${t("T","تومان")}</bdi>`;
const kindName = k => k === "income" ? t("Income","درآمد") : t("Expenses","هزینه‌ها");
const monthName = m => new Date(m + "-01T12:00Z").toLocaleDateString(t("en-US","fa-IR-u-ca-gregory"), {
  month:"long", year:"numeric", timeZone:"UTC"
});
const kinds = {
  expense:["food","home","transport","shopping","health","fun","bills","other"],
  income:["salary","freelance","gift","other"]
};
const labels = {
  all:"کل ماه", food:"خوراک", home:"خانه", transport:"رفت‌وآمد", shopping:"خرید", health:"سلامت",
  fun:"تفریح", bills:"قبوض", other:"سایر", salary:"حقوق", freelance:"پروژه", gift:"هدیه"
};
const label = key => t(key === "all" ? "Overall" : key[0].toUpperCase()+key.slice(1),labels[key]);
const sum = list => list.reduce((s,r) => s+r.amount,0);
const spent = key => sum(rows.filter(r => r.kind === "expense" && (key === "all" || key === r.category)));
const tabNames = () => ({
  overview:t("Overview","نمای کلی"), ledger:t("Transactions","تراکنش‌ها"),
  budgets:t("Budgets","بودجه‌ها"), telegram:t("Telegram","تلگرام")
});
const action = (name,title,cls="",attr="") =>
  `<button type="button" class="${cls}" data-action="${name}" ${attr}>${title}</button>`;
const options = (keys,selected,translate=label) => keys.map(k =>
  `<option value="${k}" ${k === selected ? "selected" : ""}>${translate(k)}</option>`).join("");
const heading = (title,extra="") => `<div class="title"><h2>${title}</h2>${extra}</div>`;
const empty = text => `<div class="empty">${text}</div>`;
const tag = text => `<span class="tag">${text}</span>`;
const paths = {
  net:"M3 16l6-6 4 4 8-9m-7 0h7v7", income:"M19 5 5 19M5 7v12h12",
  expense:"M5 19 19 5M7 5h12v12", home:"M3 11l9-8 9 8v10h-6v-7H9v7H3z",
  food:"M4 3v6q3 4 6 0V3M7 3v18M19 21V3q-5 1-5 10h5",
  shopping:"M4 8h16l1 13H3zM8 10V6a4 4 0 0 1 8 0v4",
  health:"M9 3h6v6h6v6h-6v6H9v-6H3V9h6z",
  transport:"M3 12l3-7h12l3 7v6H3zM3 12h18M6 18v2m12-2v2M7 15h1m8 0h1",
  bills:"M5 3h14v18l-4-2-3 2-3-2-4 2zM9 8h6m-6 5h5",
  fun:"M10 17V5l10-2v12M10 17a3 3 0 1 1-3-3h3m10 1a3 3 0 1 1-3-3h3"
};
const icon = key => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
  stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[key] || paths.income}"/></svg>`;

function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => $("toast").hidden = true, 3200);
}

function lock() {
  token = "";
  requestId++;
  sessionStorage.removeItem("tallyflux");
  sessionStorage.removeItem("expiry");
  rows = [];
  limits = {};
  $("dialog").close();
  $("dialog").innerHTML = "";
  render();
}

async function api(path, data) {
  const headers = {Authorization:"Bearer " + token};
  if (data) headers["Content-Type"] = "application/json";
  const response = await fetch("/api/" + path, {
    method:data ? "POST" : "GET", headers, body:data ? JSON.stringify(data) : undefined
  });
  if (response.status === 401) {
    lock();
    throw Error(t("Invalid code or expired session. Send /pair again.","کد نامعتبر یا نشست منقضی شده. دوباره /pair را بفرستید."));
  }
  if (response.status === 409) throw Error(t("Entry changed. Refresh and retry.","تراکنش تغییر کرده است. صفحه را تازه کنید."));
  if (!response.ok) throw Error(t("Request failed. Check the values.","درخواست ناموفق بود. مقادیر را بررسی کنید."));
  return response.json();
}

async function refresh(target=month) {
  if (!token) return render();
  const id = ++requestId;
  $("workspace").setAttribute("aria-busy","true");
  try {
    const data = sample ? sample.read(target) : await api("month?m="+target);
    if (id !== requestId) return;
    month = target;
    day = data.today;
    rows = data.rows;
    limits = data.limits;
    render();
  } catch (e) {
    toast(e.message);
    if (token) $("workspace").innerHTML = empty(action("refresh",t("Try again","تلاش مجدد")));
  } finally {
    $("workspace").removeAttribute("aria-busy");
  }
}

function render() {
  root.lang = t("en","fa");
  root.dir = t("ltr","rtl");
  root.dataset.theme = theme;
  $("theme").value = theme;
  $("theme").setAttribute("aria-label",t("Theme","تم"));
  $("lang").textContent = t("فارسی","English");
  $("status").textContent = sample ? t("Offline preview","پیش‌نمایش آفلاین") : t("Local console","داشبورد محلی");
  $("logout").hidden = !token;
  $("logout").textContent = sample ? t("Reset","بازنشانی") : t("Sign out","خروج");
  $("footer").textContent = token ? t("N  New entry   ·   Esc  Close   /   Gregorian months · UTC+03:30",
    "ثبت با N  ·  بستن با Esc  /  ماه میلادی · ساعت تهران") : t("Private ledger","دفتر شخصی");
  $("nav").innerHTML = token ? Object.entries(tabNames()).map(([k,v]) =>
    action(k,v,page === k ? "active" : "",page === k ? 'aria-current="page"' : "")).join("") : "";
  const logo = '<h1 dir="ltr">Tally<span>Flux</span></h1>';
  if (!token) {
    $("workspace").innerHTML = `<form id="pair" class="box login">${logo}
      <p>${t("Send <code>/pair</code> in your private bot chat or offline terminal. Enter the one-time code within two minutes.",
      "در گفت‌وگوی خصوصی ربات یا ترمینال آفلاین، دستور <code>/pair</code> را بفرستید و تا دو دقیقه کد را وارد کنید.")}</p>
      <label>${t("Pairing code","کد اتصال")}<input id="code" dir="ltr" autocomplete="one-time-code" required maxlength="12"></label>
      <button class="primary">${t("Open dashboard","ورود به داشبورد")}</button></form>`;
    $("pair").onsubmit = async e => {
      e.preventDefault();
      try {
        token = (await api("pair",{code:$("code").value})).token;
        sessionStorage.setItem("tallyflux",token);
        sessionStorage.setItem("expiry",String(Date.now()+3600000));
        await refresh(day.slice(0,7));
      } catch (err) { toast(err.message); }
    };
    return;
  }
  const descriptions = {
    overview:t("Monthly cash flow · Amounts in tomans","گردش مالی ماهانه · مبالغ به تومان"),
    ledger:t("Search, edit or export this month’s entries","جست‌وجو، ویرایش و خروجی تراکنش‌های این ماه"),
    budgets:t("Monthly spending limits · Amounts in tomans","سقف هزینه‌های ماهانه · مبالغ به تومان"),
    telegram:t("Private chat commands and examples","فرمان‌ها و نمونه‌های گفت‌وگوی خصوصی")
  };
  const button = page === "budgets" ? action("budget",t("+ Set budget","＋ تعیین بودجه"),"primary")
    : action("new",t("+ Add entry","＋ ثبت تراکنش"),"primary");
  $("workspace").innerHTML = `<div class="head"><div>${logo}<p>${descriptions[page]}</p></div>
    <div class="actions"><div class="month" dir="ltr">
    ${action("prev","‹","",'aria-label="'+t("Previous month","ماه قبل")+'" '+(month==="1900-01"?"disabled":""))}
    ${action("pick",monthName(month))} ${action("next","›","",'aria-label="'+t("Next month","ماه بعد")+'" '+(month==="2199-12"?"disabled":""))}
    </div>${button}</div></div><div id="view"></div>`;
  ({overview, ledger, budgets, telegram})[page]();
}

function overview() {
  const income = sum(rows.filter(r => r.kind === "income"));
  const cost = spent("all");
  const stats = [["net",t("Net cash flow","خالص ماه"),income-cost,"accent"],
                 ["income",kindName("income"),income,"secondary"],
                 ["expense",kindName("expense"),cost,"negative"]];
  const more = (key,title) => action(key,title+" "+t("→","←"),"link");
  $("view").innerHTML = `<div class="stats">${stats.map(([key,title,value,color]) =>
    `<div class="stat"><div class="line">${title}<span class="${color}">${icon(key)}</span></div>
      <strong><bdi>${number(value)}</bdi></strong></div>`).join("")}</div>
    <div class="columns">
      <section class="box">${heading(t("Net cash flow","روند خالص ماه"),tag(t("Cumulative","تجمعی")))}
        <div class="chart" id="chart"></div></section>
      <section class="box">${heading(t("Spending mix","سهم هزینه‌ها"),tag(t("By category","به تفکیک دسته")))}
        ${mix(cost)}</section>
      <section class="box">${heading(t("Recent transactions","آخرین تراکنش‌ها"),more("ledger",t("View all","مشاهده همه")))}
        ${rowList(rows.slice(0,4))}</section>
      <section class="box">${heading(t("Budget usage","مصرف بودجه"),more("budgets",t("Manage","مدیریت")))}
        ${limitKeys().slice(0,4).map(k => meter(k,false)).join("") || empty(action("budget",t("Set a monthly budget","تعیین بودجهٔ ماه"),"link"))}</section>
    </div>`;
  plot();
}

function plot() {
  const end = new Date(Date.UTC(+month.slice(0,4),+month.slice(5),0)).getUTCDate();
  const changes = Array(end).fill(0);
  for (const r of rows) changes[+r.date.slice(8)-1] += r.amount*(r.kind==="income"?1:-1);
  let balance = 0;
  const values = changes.map(change => balance += change);
  if (!rows.length) {
    $("chart").innerHTML = empty(t("Add a transaction to see the trend.","با اولین تراکنش، نمودار فعال می‌شود."));
    return;
  }
  const low = Math.min(0,...values), high = Math.max(0,...values) || (low === 0 ? 1 : 0);
  const x = i => 72 + 540*i/(end-1);
  const y = n => 188 - 168*(n-low)/(high-low);
  const compact = n => Intl.NumberFormat(t("en","fa"),{notation:"compact",maximumFractionDigits:1}).format(n);
  const path = values.map((n,i) => `${x(i)},${y(n)}`).join(" ");
  const lines = [0,.25,.5,.75,1].map(f => {
    const n = low + (high-low)*f;
    return `<path d="M72 ${y(n)}H612" stroke="var(--edge)" stroke-dasharray="4 5"/>
      <text x="62" y="${y(n)+5}" text-anchor="end">${compact(n)}</text>`;
  }).join("");
  const ticks = [0,5,10,15,20,25,end-1].map(i =>
    `<text x="${x(i)}" y="216" text-anchor="middle">${digits(i+1)}</text>`).join("");
  $("chart").innerHTML = `<svg viewBox="0 0 636 228" role="img" aria-label="${t("Cumulative net by date","خالص تجمعی به تفکیک روز")}">
    <defs><linearGradient id="fill" x2="0" y2="1"><stop stop-color="var(--a)" stop-opacity=".32"/>
    <stop offset="1" stop-color="var(--a)" stop-opacity=".01"/></linearGradient></defs>
    ${lines}${ticks}<polygon fill="url(#fill)" points="72,${y(0)} ${path} 612,${y(0)}"/>
    <polyline fill="none" stroke="var(--a)" stroke-width="3" stroke-linejoin="round" points="${path}"/>
    <circle id="point" r="5" cx="612" cy="${y(values.at(-1))}" fill="var(--a)" stroke="var(--panel)" stroke-width="2"/>
    </svg><div id="tip" hidden></div>`;
  const svg = $("chart").querySelector("svg");
  svg.onpointermove = event => {
    const rect = svg.getBoundingClientRect();
    const d = Math.round(((event.clientX-rect.left)*636/rect.width-72)*(end-1)/540);
    if (d<0 || d>=end) return;
    $("point").setAttribute("cx",x(d));
    $("point").setAttribute("cy",y(values[d]));
    $("tip").hidden = false;
    $("tip").style.left = (d>end/2?15:55)+"%";
    $("tip").textContent = digits(d+1)+"  /  "+number(values[d]);
  };
  svg.onpointerleave = () => $("tip").hidden = true;
}

function mix(cost) {
  if (!cost) return empty(t("No expenses this month.","این ماه هزینه‌ای ثبت نشده است."));
  const colors = ["var(--a)","var(--b)","#ffbd69","#b29aff","#f87e99","#5ea0ff","#b5cc78","#b7c8ce"];
  let start = 0;
  const stops = [], legend = [];
  const categories = kinds.expense.filter(k=>spent(k)).sort((a,b)=>spent(b)-spent(a));
  for (const [i,k] of categories.entries()) {
    const fraction = spent(k)*100/cost;
    const gap = Math.min(fraction/4,.55);
    stops.push(`${colors[i]} ${start}% ${start+fraction-gap}% ,var(--bg) ${start+fraction-gap}% ${start+fraction}%`);
    start += fraction;
    legend.push(`<div class="line" title="${number(spent(k))}"><span><span class="dot" style="background:${colors[i]}"></span>${label(k)}</span>
      <bdi class="mono">${digits(Math.round(fraction))}%</bdi></div>`);
  }
  return `<div class="split"><div class="ring" style="background:conic-gradient(${stops.join(",")})">
    <div><strong>${digits(categories.length)}</strong><small>${t("Categories","دسته")}</small></div></div>
    <div class="legend">${legend.join("")}</div></div>`;
}

function rowList(list) {
  return list.map(r => {
    const plus = r.kind === "income";
    return action("edit:"+r.id, `<span class="icon ${plus?"":"secondary"}">${icon(plus?"income":r.category in paths?r.category:"expense")}</span>
      <span><b dir="auto">${escapeText(r.note || label(r.category))}</b>
      <small>${label(r.category)} · <bdi>${digits(r.date)}</bdi></small></span>
      <span class="amount ${plus?"positive":"negative"}">${plus?"+":"−"}${number(r.amount)}</span>`,"row");
  }).join("") || empty(t("No matching transactions.","تراکنشی پیدا نشد."));
}

function ledger() {
  const all = (id, title, opts) => `<select id="${id}" aria-label="${title}"><option value="">${title}</option>${opts}</select>`;
  $("view").innerHTML = `<section class="box" style="margin-top:20px">
    ${heading(tabNames().ledger,action("csv",t("Export CSV ↓","خروجی CSV ↓")))}
    <div class="filters"><input type="search" id="search" placeholder="${t("Search notes or categories…","جست‌وجو در یادداشت یا دسته…")}">
      ${all("typeFilter",t("All types","همه انواع"),options(Object.keys(kinds),"",kindName))}
      ${all("catFilter",t("All categories","همه دسته‌ها"),options(Object.keys(labels).slice(1)))}</div>
    <div class="line" id="subtotal"></div><div id="results"></div><div id="more"></div>
  </section>`;
  let count = 20;
  const filter = () => {
    const query = $("search").value.trim().toLowerCase();
    const matches = rows.filter(r => (!$("typeFilter").value || r.kind === $("typeFilter").value)
      && (!$("catFilter").value || r.category === $("catFilter").value)
      && (r.note+" "+label(r.category)+" "+r.category).toLowerCase().includes(query));
    $("subtotal").innerHTML = `<small>${number(matches.length)} ${t("entries","تراکنش")}</small>
      <small>${t("Net","خالص")} · ${money(matches.reduce((n,r)=>n+(r.kind==="income"?1:-1)*r.amount,0))}</small>`;
    $("results").innerHTML = rowList(matches.slice(0,count));
    $("more").innerHTML = matches.length > count ? '<button id="load">'+t("Load more","بیشتر")+'</button>' : "";
    if ($("load")) $("load").onclick = () => { count += 20; filter(); };
    const exportBtn = document.querySelector('[data-action="csv"]');
    exportBtn.disabled = !matches.length;
    exportBtn.onclick = () => exportCsv(matches);
  };
  for (const id of ["search","typeFilter","catFilter"]) $(id).oninput = () => { count = 20; filter(); };
  filter();
}

function exportCsv(list) {
  const fields = ["date","kind","category","amount","note"];
  const cell = v => {
    let text = String(v);
    if (/^[\s\u200c]*[=+\-@]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"','""') + '"';
  };
  const csv = ["date,kind,category,tomans,note",...list.map(r=>fields.map(k=>cell(r[k])).join(","))];
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["\ufeff"+csv.join("\r\n")],{type:"text/csv;charset=utf-8"}));
  a.download = "TallyFlux-"+month+".csv";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}

const limitKeys = () => ["all",...kinds.expense].filter(k=>limits[k]);
function meter(k, details) {
  const n = spent(k), limit = limits[k], pct = n*100/limit;
  const color = pct >= 100 ? "var(--red)" : pct >= 80 ? "var(--yellow)" : "var(--a)";
  return `<div class="budget">
    <div class="line"><span>${details ? money(n) : label(k)}</span>
      <span style="color:${color}" class="mono">${number(Math.round(pct))}%</span></div>
    <div class="track"><i style="width:${Math.min(pct,100)}%;background:${color}"></i></div>
    ${details ? `<small>${n>limit?t("Over by","مازاد"):t("Remaining","مانده")} ${money(Math.abs(n-limit))}
      · ${t("Limit","سقف")} ${money(limit)}</small>`:""}</div>`;
}

function budgets() {
  $("view").innerHTML = `<div class="cards">${limitKeys().map(k=>`<section class="box">
    ${heading(label(k),action("budget:"+k,t("Edit","ویرایش"),"link"))}
    ${meter(k,true)}</section>`).join("")}</div>
    ${limitKeys().length ? "" : empty(t("No limits set. Choose Set budget to start.","با «تعیین بودجه» اولین سقف را ثبت کنید."))}
    <p class="hint" style="margin-top:20px">${t("Category limits are part of your overall spending. Telegram flags expenses at 80% and above.",
    "هزینهٔ هر دسته در جمع ماه هم محاسبه می‌شود. از ۸۰٪ مصرف بودجه به بعد، ربات هنگام ثبت هزینه هشدار می‌دهد.")}</p>`;
}

function telegram() {
  const examples = [
    ["-85000 food "+t("Lunch","ناهار"),t("Quick expense","ثبت سریع هزینه")],
    ["+9000000 salary",t("Record income","ثبت درآمد")],
    ["/budget 2500000 food "+month,t("Limit food spending","سقف خوراک")],
    ["/chart "+month,t("Category chart","نمودار دسته‌ها")],
    ["/list "+month,t("Review or delete","بررسی یا حذف")],
    ["/pair",t("Pair this computer","اتصال رایانه")],
    ["/lang",t("Change language","تغییر زبان")],
    ["/help",t("All categories","همهٔ دسته‌ها")]
  ];
  const income = sum(rows.filter(r=>r.kind==="income")), cost=spent("all");
  const report = [kindName("income")+"  "+number(income),kindName("expense")+"  "+number(cost),
                  t("Net","خالص")+"  "+number(income-cost)].join("\n");
  $("view").innerHTML = `<div class="columns">
    <section class="box guide">${heading(t("Command reference","راهنمای فرمان‌ها"),tag("Bot API"))}
    <p>${t("Send commands in your private chat. Amounts are in whole tomans.","فرمان‌ها را در چت خصوصی بفرستید. مبالغ به تومان کامل هستند.")}</p>
    ${examples.map(([cmd,desc])=>`<div class="line"><code>${cmd}</code><span>${desc}</span></div>`).join("")}</section>
    <section class="box guide">${heading(t("Chat preview","پیش‌نمایش گفت‌وگو"),tag(unit()))}
    <div class="transcript"><div class="bubble out"><code>/report ${month}</code></div>
    <div class="bubble"><b dir="ltr">TallyFlux / ${month}</b>\n${report}</div>
    <div class="bubble out"><code>/chart ${month}</code></div>
    <div class="bubble">${kindName("expense")} · ${number(cost)}
    ${kinds.expense.filter(k=>spent(k)).sort((a,b)=>spent(b)-spent(a)).map(k=>{
      const count = Math.round(spent(k)*12/cost);
      return `${label(k)}  ${number(spent(k))}\n<span class="accent">${"▰".repeat(count)}</span><span class="muted">${"▱".repeat(12-count)}</span>`;
    }).join("\n")}</div></div></section></div>`;
}

function modal(title,content,submit,save=t("Save","ذخیره"),extra="") {
  const dialog = $("dialog");
  dialog.innerHTML = `<form id="form"><div class="line dialogHead">
    <h2 id="modalTitle">${title}</h2>${action("close","×","",'aria-label="'+t("Close","بستن")+'"')}</div>
    ${content}<p role="alert" id="error" class="error"></p>
    <div class="actions">${extra}<button type="submit" class="primary">${save}</button></div></form>`;
  $("form").onsubmit = async e => {
    e.preventDefault();
    const btn = e.submitter || $("form").querySelector("button[type=submit]");
    if (btn.disabled) return;
    btn.disabled = true;
    try {
      await submit();
      dialog.close();
    } catch (err) {
      if ($("error")) $("error").textContent = err.message;
      btn.disabled = false;
    }
  };
  if (!dialog.open) dialog.showModal();
  dialog.querySelector("input,select,button[type=submit]").focus();
}
const amountField = value => `<label>${t("Amount · tomans","مبلغ به تومان")}
  <input id="amount" required inputmode="numeric" dir="ltr" maxlength="15" value="${value||""}" placeholder="250,000"></label>`;
function readAmount() {
  const raw = $("amount").value.trim().replace(/[۰-۹٠-٩]/g,d=>d.charCodeAt(0)%16).replace(/[٬،]/g,",");
  if (!/^(?:\d{1,12}|\d{1,3}(?:,\d{3}){1,3})$/.test(raw) || !Number(raw.replaceAll(",","")))
    throw Error(t("Use 1–12 digits, whole tomans only.","مبلغ مثبت و صحیح تا ۱۲ رقم وارد کنید."));
  return Number(raw.replaceAll(",",""));
}

async function change(data) {
  if (sample) sample.change(data);
  else await api("change",data);
  await refresh(data.date?.slice(0,7) || month);
  toast(t("Ledger updated","دفتر به‌روز شد"));
}

function edit(row) {
  const kind = row?.kind || "expense";
  const date = row?.date || (month === day.slice(0,7) ? day : month+"-01");
  const title = row ? t("Edit transaction","ویرایش تراکنش") : t("New transaction","ثبت تراکنش");
  const remove = row ? action("delete:"+row.id,t("Delete","حذف"),"danger") : "";
  modal(title,`<div class="fields">
    <label>${t("Type","نوع")}<select id="kind">${options(Object.keys(kinds),kind,kindName)}</select></label>
    <label>${t("Category","دسته")}<select id="category">${options(kinds[kind],row?.category)}</select></label></div>
    ${amountField(row?.amount)}
    <label>${t("Gregorian date","تاریخ میلادی")}<input type="date" id="date" min="1900-01-01" max="2199-12-31" dir="ltr" required value="${date}"></label>
    <label>${t("Note (optional)","یادداشت (اختیاری)")}<input id="note" dir="auto" maxlength="80" value="${escapeText(row?.note||"")}"></label>`,
    () => change({op:row?"edit":"add",id:row?.id,rev:row?.rev,kind:$("kind").value,
      amount:readAmount(),category:$("category").value,date:$("date").value,note:$("note").value.trim()}),
    t("Save entry","ذخیرهٔ تراکنش"),remove);
  $("kind").onchange = () => $("category").innerHTML = options(kinds[$("kind").value]);
  $("amount").focus();
}

function setBudget(key) {
  const keys = ["all",...kinds.expense];
  key ||= keys.find(k=>!limits[k]) || "all";
  modal(t("Monthly budget","بودجهٔ ماهانه")+" · "+monthName(month),
    `<label>${t("Scope","محدوده")}<select id="scope">${options(keys,key)}</select></label>${amountField(limits[key])}`,
    () => change({op:"budget",month,category:$("scope").value,amount:readAmount()}),
    t("Save limit","ذخیره سقف"),action("remove",t("Remove","حذف"),"danger",'id="remove"'));
  $("scope").onchange = () => {
    $("amount").value = limits[$("scope").value] || "";
    $("remove").hidden = !$("amount").value;
  };
  $("scope").onchange();
  $("amount").focus();
}

function navigate(step) {
  const date = new Date(Date.UTC(+month.slice(0,4),+month.slice(5)-1+step,1));
  refresh(date.toISOString().slice(0,7));
}

document.addEventListener("click",event=>{
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const [cmd,key] = button.dataset.action.split(":");
  const row = rows.find(r=>r.id===Number(key));
  if (Object.hasOwn(tabNames(),cmd)) {
    page = cmd;
    render();
  } else if (cmd==="next" || cmd==="prev") navigate(cmd==="next"?1:-1);
  else if (cmd==="refresh") refresh();
  else if (cmd==="pick") modal(t("Choose month","انتخاب ماه"),
    `<label>${t("Gregorian month","ماه میلادی")}<input id="period" type="month" dir="ltr" min="1900-01" max="2199-12"
      required value="${month}" pattern="(19|20|21)[0-9]{2}-(0[1-9]|1[0-2])"></label>`,
    () => refresh($("period").value),t("Open","نمایش"));
  else if (cmd==="new" || cmd==="edit") edit(row);
  else if (cmd==="budget") setBudget(key);
  else if (cmd==="close") $("dialog").close();
  else if (cmd==="delete" || cmd==="remove") {
    const data = row ? {op:"delete",id:row.id,rev:row.rev} : {op:"budget",month,category:$("scope").value,amount:null};
    const detail = row ? escapeText(row.note || label(row.category))+" · "+money(row.amount) : label(data.category);
    modal(row?t("Delete transaction?","تراکنش حذف شود؟"):t("Remove limit?","سقف حذف شود؟"),
      `<p>${detail}</p>`,()=>change(data),t("Confirm deletion","تأیید حذف"),action("close",t("Cancel","لغو")));
  }
});

$("lang").onclick = () => {
  fa = !fa;
  local.write("lang",t("en","fa"));
  render();
};
$("theme").onchange = e => {
  root.dataset.theme = theme = e.target.value;
  local.write("theme",theme);
};
$("logout").onclick = async () => {
  if (sample) {
    modal(t("Reset preview?","پیش‌نمایش بازنشانی شود؟"),
      t("Your sample edits will be discarded.","تغییرات داده‌های نمونه پاک می‌شود."),
      () => {sample.reset(); page="overview";return refresh(day.slice(0,7));},t("Reset","بازنشانی"));
  } else {
    try { await api("logout",{}); } finally { lock(); }
  }
};
document.addEventListener("keydown",e=>{
  if (token && e.code==="KeyN" && !e.ctrlKey && !e.altKey && !e.metaKey &&
      !$("dialog").open && !e.target.matches("input,select,textarea")) {
    e.preventDefault();
    edit();
  }
});
window.addEventListener("focus",()=>{
  if (!token || sample) return;
  if (Date.now() >= Number(sessionStorage.getItem("expiry"))) return lock();
  if (!$("dialog").open && page !== "ledger") refresh();
});
if (!sample) setInterval(()=>{
  if (token && Date.now() >= Number(sessionStorage.getItem("expiry"))) return lock();
  if (token && !document.hidden && !$("dialog").open && page==="overview") refresh();
},30000);
$("workspace").textContent = t("Loading…","در حال بارگذاری…");
refresh();
