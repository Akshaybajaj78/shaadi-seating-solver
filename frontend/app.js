const state = { data: null };

const $ = (id) => document.getElementById(id);

async function api(path, body) {
  const options = body
    ? {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    : {};
  const res = await fetch(`/api/${path}`, options);
  if (!res.ok) throw new Error(`${path} failed (${res.status})`);
  return res.json();
}

function flagsFor(guest) {
  const flags = [];
  if (guest.wheelchair) flags.push("♿");
  if (guest.needs_warm || guest.age >= 65) flags.push("🧣");
  return flags.join(" ");
}

function renderScoreboard(plan) {
  const board = $("scoreboard");
  board.hidden = !plan;
  if (!plan) return;
  $("score").textContent = Math.round(plan.score);
  $("violations").textContent = plan.hard_violations;
  $("moved").textContent = plan.moved.length;
}

function renderTables(data) {
  const { tables, guests, plan } = data;
  const byId = new Map(guests.map((g) => [g.id, g]));
  const moved = new Set(plan?.moved ?? []);
  const assigned = plan?.assignment ?? {};

  const seats = new Map(tables.map((t) => [t.id, []]));
  for (const [gid, tid] of Object.entries(assigned)) {
    const guest = byId.get(gid);
    if (guest && seats.has(tid)) seats.get(tid).push(guest);
  }

  const host = $("tables");
  host.innerHTML = "";
  for (const table of tables) {
    const seated = seats.get(table.id).sort((a, b) => a.name.localeCompare(b.name));
    const card = document.createElement("article");
    card.className = `table-card warmth-${table.warmth}`;

    const head = document.createElement("header");
    head.innerHTML = `
      <h2>${table.name}</h2>
      <span class="capacity">${seated.length}/${table.capacity}</span>`;
    card.append(head);

    const climate = document.createElement("p");
    climate.className = "climate";
    climate.textContent = `🔥 ${table.warmth} · 🌬 ${table.draught}${
      table.wheelchair_slots ? ` · ♿ ${table.wheelchair_slots}` : ""
    }`;
    card.append(climate);

    const list = document.createElement("ul");
    list.className = "seats";
    for (const guest of seated) {
      const li = document.createElement("li");
      li.className = "seat";
      if (moved.has(guest.id)) li.classList.add("moved");
      if (guest.wheelchair) li.classList.add("wheelchair");
      li.title = `${guest.family} · age ${guest.age}`;
      li.textContent = `${flagsFor(guest)} ${guest.name}`.trim();
      list.append(li);
    }
    for (let i = seated.length; i < table.capacity; i += 1) {
      const li = document.createElement("li");
      li.className = "seat empty";
      list.append(li);
    }
    card.append(list);
    host.append(card);
  }
}

function renderRules(rules, guests) {
  const byId = new Map(guests.map((g) => [g.id, g]));
  const host = $("rules");
  host.innerHTML = "";
  for (const rule of rules) {
    const li = document.createElement("li");
    const a = byId.get(rule.a)?.name ?? rule.a;
    const b = byId.get(rule.b)?.name ?? rule.b;
    li.textContent =
      rule.kind === "apart" ? `🚫 ${a} ↔ ${b}` : `💞 ${a} ↔ ${b}`;
    host.append(li);
  }
}

function renderGuests(guests) {
  const families = new Map();
  for (const guest of guests) {
    if (!families.has(guest.family)) families.set(guest.family, []);
    families.get(guest.family).push(guest);
  }
  const host = $("guests");
  host.innerHTML = "";
  for (const [family, members] of [...families.entries()].sort()) {
    const group = document.createElement("div");
    group.className = "family";
    const heading = document.createElement("h3");
    heading.textContent = `${family} · ${members.length}`;
    group.append(heading);
    for (const guest of members) {
      const row = document.createElement("p");
      row.className = "guest";
      row.textContent = `${flagsFor(guest)} ${guest.name}`.trim();
      group.append(row);
    }
    host.append(group);
  }
}

function render() {
  const data = state.data;
  renderScoreboard(data.plan);
  renderTables(data);
  renderRules(data.rules, data.guests);
  renderGuests(data.guests);
}

async function run(path, body, button) {
  const label = button?.textContent;
  if (button) {
    button.disabled = true;
    button.textContent = "Working…";
  }
  try {
    state.data = await api(path, body);
    render();
  } catch (err) {
    console.error(err);
    alert(`Could not reach the solver: ${err.message}`);
  } finally {
    if (button) {
      button.disabled = false;
      button.textContent = label;
    }
  }
}

async function init() {
  try {
    state.data = await api("event");
    render();
  } catch (err) {
    console.error(err);
  }
  $("solve").addEventListener("click", (e) => run("solve", {}, e.currentTarget));
  $("reset").addEventListener("click", (e) => run("reset", {}, e.currentTarget));
  $("rsvp-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const input = $("rsvp-name");
    const name = input.value.trim();
    if (!name) return;
    run("rsvp", { name }, e.submitter ?? $("rsvp-form").querySelector("button"));
    input.value = "";
  });
}

init();
