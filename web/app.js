"use strict";

const $ = (sel) => document.querySelector(sel);
const el = (tag, cls, html) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (html !== undefined) n.innerHTML = html;
  return n;
};
const esc = (s) =>
  String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

// Highlight [K1] style citation markers in prose.
const citeMarkup = (s) => esc(s).replace(/\[(K\d+|DOC-[A-Z0-9-]+)\]/g, '<span class="cite">[$1]</span>');

async function loadCaps() {
  const caps = $("#caps");
  try {
    const h = await (await fetch("/api/health")).json();
    caps.innerHTML = "";
    const mk = (label, live) =>
      caps.appendChild(el("span", `pill ${live ? "pill-live" : "pill-offline"}`, label));
    mk(`mode: ${h.mode}`, h.mode === "live");
    mk(`Foundry IQ`, String(h.foundry_iq).includes("live"));
    mk(`Work IQ`, false);
    mk(`Fabric IQ`, false);
  } catch {
    caps.innerHTML = '<span class="pill pill-muted">offline</span>';
  }
}

async function loadCatalog() {
  const data = await (await fetch("/api/catalog")).json();
  const learner = $("#learner");
  const team = $("#team");
  data.learners.forEach((l) => {
    const o = el("option");
    o.value = l.learner_id;
    o.textContent = `${l.learner_id} · ${l.role} · ${l.certification} (${l.exam_outcome})`;
    learner.appendChild(o);
  });
  data.teams.forEach((t) => {
    const o = el("option");
    o.value = t;
    o.textContent = t;
    team.appendChild(o);
  });
  // Default to an at-risk learner for a compelling first demo.
  learner.value = "L-1004";
}

const PIPE = ["plan", "curator", "fabric", "work", "plan2", "engage", "assess", "critic", "route"];
function animatePipeline() {
  const items = [...document.querySelectorAll("#pipeline li")];
  items.forEach((i) => i.classList.remove("active", "done"));
  let i = 0;
  const t = setInterval(() => {
    if (i > 0) items[i - 1].classList.add("done");
    if (i >= items.length) {
      clearInterval(t);
      return;
    }
    items[i].classList.add("active");
    i++;
  }, 110);
  return () =>
    items.forEach((x) => {
      x.classList.remove("active");
      x.classList.add("done");
    });
}

async function run() {
  const btn = $("#run");
  btn.disabled = true;
  btn.textContent = "Orchestrating…";
  const finish = animatePipeline();
  const body = {
    learner_id: $("#learner").value || null,
    team_id: $("#team").value || null,
    topics: $("#topics").value || null,
  };
  try {
    const res = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Request failed");
    render(data);
  } catch (e) {
    $("#results").innerHTML = "";
    $("#results").appendChild(el("div", "card", `<h3>⚠️ ${esc(e.message)}</h3>`));
  } finally {
    finish();
    btn.disabled = false;
    btn.textContent = "▶ Orchestrate";
  }
}

function render(data) {
  const root = $("#results");
  root.innerHTML = "";
  const j = data.journey;

  if (j) {
    root.appendChild(readinessCard(j));
    const grid = el("div", "grid-2");
    grid.appendChild(planCard(j));
    grid.appendChild(engagementCard(j));
    root.appendChild(grid);
    const grid2 = el("div", "grid-2");
    grid2.appendChild(assessmentCard(j));
    grid2.appendChild(citationsCard(j));
    root.appendChild(grid2);
  }
  if (data.team_insight) root.appendChild(teamCard(data.team_insight));
  root.appendChild(traceCard(data.trace));
}

function readinessCard(j) {
  const s = j.semantic;
  const pct = Math.round(s.readiness_score * 100);
  const color = s.readiness_band === "ready" ? "var(--green)" : s.readiness_band === "approaching" ? "var(--amber)" : "var(--red)";
  const c = el("div", "card");
  c.innerHTML = `
    <h3>Readiness <span class="sub">${esc(j.learner_id)} · ${esc(j.role)} · ${esc(j.certification)}</span></h3>
    <div class="readiness">
      <div class="gauge" style="--val:${pct}; --gauge-c:${color}"><span>${pct}%</span></div>
      <div>
        <div class="band ${esc(s.readiness_band)}">${esc(s.readiness_band)}</div>
        <div class="rationale">${s.rationale.map(esc).join("<br>")}</div>
        <div class="tags">${s.skill_gaps.map((g) => `<span class="tag ${esc(g.priority)}">${esc(g.skill)}</span>`).join("") || '<span class="tag">no skill gaps</span>'}</div>
      </div>
    </div>
    <div class="next-step">→ ${esc(j.next_step)}</div>`;
  return c;
}

function planCard(j) {
  const p = j.study_plan;
  const c = el("div", "card");
  c.innerHTML = `<h3>📅 Study Plan <span class="sub">${p.total_weeks} wks · ${p.weekly_hours}h/wk</span></h3>
    <div class="rationale">${esc(p.capacity_note)}</div>`;
  p.blocks.forEach((b) => {
    c.appendChild(
      el(
        "div",
        "block",
        `<span class="wk">W${b.week}</span>
         <div><div>${esc(b.focus_area)}</div><div class="meta">${esc(b.day_hint)} · ${esc(b.slot_hint)} ${b.citations.map((r) => `<span class="cite">[${esc(r)}]</span>`).join("")}</div></div>
         <span class="hrs">${b.hours}h</span>`
      )
    );
  });
  return c;
}

function engagementCard(j) {
  const c = el("div", "card");
  c.innerHTML = `<h3>🔔 Engagement <span class="sub">Work IQ-aware nudges</span></h3>`;
  j.nudges.forEach((n) => {
    c.appendChild(
      el("div", "nudge", `<div class="when">${esc(n.when)} · ${esc(n.channel)}</div><div>${esc(n.message)}</div><div class="why">${esc(n.rationale)}</div>`)
    );
  });
  return c;
}

function assessmentCard(j) {
  const a = j.assessment;
  const c = el("div", "card");
  c.innerHTML = `<h3>📝 Assessment <span class="verdict ${esc(a.verdict)}">${esc(a.verdict)}</span></h3>
    <div class="rationale">Estimated readiness score: <strong>${a.estimated_score}%</strong><br>${esc(a.recommendation)}</div>`;
  const ul = el("ul", "clean");
  a.questions.forEach((q) => {
    ul.appendChild(
      el("li", "", `<strong>${esc(q.skill)}</strong> ${q.citations.map((r) => `<span class="cite">[${esc(r)}]</span>`).join("")}<br><span class="rationale">${esc(q.stem)}</span>`)
    );
  });
  c.appendChild(ul);
  return c;
}

function citationsCard(j) {
  const c = el("div", "card");
  c.innerHTML = `<h3>📚 Grounding <span class="sub">Foundry IQ · ${j.grounding.live ? "live" : "offline corpus"}</span></h3>
    <div class="rationale">Sub-queries: ${j.grounding.sub_queries.map(esc).join(" · ")}</div>`;
  j.grounding.citations.forEach((ct) => {
    c.appendChild(
      el("div", "cite-item", `<span class="cite">[${esc(ct.ref)}]</span> <strong>${esc(ct.title)}</strong> <span class="src">${esc(ct.source_id)}</span><div class="snip">${esc(ct.snippet)}</div>`)
    );
  });
  return c;
}

function teamCard(t) {
  const c = el("div", "card");
  const pct = Math.round(t.avg_readiness * 100);
  c.innerHTML = `<h3>👥 Manager Insights <span class="sub">${esc(t.team_id)} · ${t.learner_count} learners · avg ${pct}%</span></h3>
    <div class="next-step">${esc(t.headline)}</div>`;
  const grid = el("div", "grid-2");
  const risks = el("div");
  risks.innerHTML = "<strong>Risks</strong>";
  const ru = el("ul", "clean");
  t.risks.forEach((r) => ru.appendChild(el("li", "", esc(r))));
  risks.appendChild(ru);
  const acts = el("div");
  acts.innerHTML = "<strong>Recommended actions</strong>";
  const au = el("ul", "clean");
  t.actions.forEach((a) => au.appendChild(el("li", "", esc(a))));
  acts.appendChild(au);
  grid.appendChild(risks);
  grid.appendChild(acts);
  c.appendChild(grid);
  return c;
}

function traceCard(trace) {
  const c = el("div", "card");
  c.innerHTML = `<h3>🧠 Reasoning Trace <span class="sub">${trace.length} steps · Planner → Executor → Critic</span></h3>`;
  trace.forEach((s) => {
    const grounded = s.grounded ? ' <span class="gicon">● grounded</span>' : "";
    c.appendChild(
      el(
        "div",
        "trace-step",
        `<div class="agent">${esc(s.agent)}</div>
         <div class="stage ${esc(s.stage)}">${esc(s.stage)}</div>
         <div><div class="summary">${citeMarkup(s.summary)}${grounded}</div>${s.detail ? `<div class="detail">${citeMarkup(s.detail)}</div>` : ""}</div>`
      )
    );
  });
  return c;
}

$("#run").addEventListener("click", run);
loadCaps();
loadCatalog();
