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

function currentWeights() {
  return {
    warmth: Number($("w-warmth").value),
    family: Number($("w-family").value),
    stability: Number($("w-stability").value),
  };
}

function syncWeights(weights) {
  for (const key of ["warmth", "family", "stability"]) {
    const input = $(`w-${key}`);
    input.value = weights?.[key] ?? input.value;
    input.nextElementSibling.textContent = input.value;
  }
}

function renderScoreboard(plan) {
  const board = $("scoreboard");
  board.hidden = !plan;
  if (!plan) return;
  $("score").textContent = Math.round(plan.score);
  $("violations").textContent = plan.hard_violations;
  $("moved").textContent = plan.moved.length;
}

function makeSeat(guest, moved, pinned) {
  const li = document.createElement("li");
  li.className = "seat";
  li.draggable = true;
  li.dataset.guest = guest.id;
  if (moved.has(guest.id)) li.classList.add("moved");
  if (pinned) li.classList.add("pinned");
  if (guest.wheelchair) li.classList.add("wheelchair");
  li.title = `${guest.family} · age ${guest.age}${pinned ? " · pinned" : ""}`;
  li.textContent = `${pinned ? "📌 " : ""}${flagsFor(guest)} ${guest.name}`.trim();
  li.addEventListener("dragstart", (e) => {
    e.dataTransfer.setData("text/guest", guest.id);
    e.dataTransfer.effectAllowed = "move";
  });
  if (pinned) li.addEventListener("dblclick", () => unpinGuest(guest.id));
  return li;
}

function renderTables(data) {
  const { tables, guests, plan, pins } = data;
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
    card.dataset.table = table.id;

    card.addEventListener("dragover", (e) => {
      e.preventDefault();
      card.classList.add("drop");
    });
    card.addEventListener("dragleave", () => card.classList.remove("drop"));
    card.addEventListener("drop", (e) => {
      e.preventDefault();
      card.classList.remove("drop");
      const gid = e.dataTransfer.getData("text/guest");
      if (gid && assigned[gid] !== table.id) pinGuest(gid, table.id);
    });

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
      list.append(makeSeat(guest, moved, Boolean(pins[guest.id])));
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
    li.textContent = rule.kind === "apart" ? `🚫 ${a} ↔ ${b}` : `💞 ${a} ↔ ${b}`;
    host.append(li);
  }
}

function renderGuests(guests, pins) {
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
      row.draggable = true;
      row.dataset.guest = guest.id;
      row.textContent = `${pins[guest.id] ? "📌 " : ""}${flagsFor(guest)} ${
        guest.name
      }`.trim();
      row.addEventListener("dragstart", (e) =>
        e.dataTransfer.setData("text/guest", guest.id)
      );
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
  renderGuests(data.guests, data.pins);
  $("clear-pins").disabled = Object.keys(data.pins).length === 0;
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

function pinGuest(guest, table) {
  run("pin", { guest, table });
}

function unpinGuest(guest) {
  run("unpin", { guest });
}

async function init() {
  try {
    state.data = await api("event");
    syncWeights(state.data.weights);
    render();
  } catch (err) {
    console.error(err);
  }
  $("solve").addEventListener("click", (e) =>
    run("solve", currentWeights(), e.currentTarget)
  );
  $("reset").addEventListener("click", async (e) => {
    await run("reset", {}, e.currentTarget);
    syncWeights(state.data.weights);
  });
  $("clear-pins").addEventListener("click", (e) =>
    run("clear-pins", {}, e.currentTarget)
  );
  $("print").addEventListener("click", () => window.print());
  for (const input of document.querySelectorAll(".sliders input")) {
    input.addEventListener("input", () => {
      input.nextElementSibling.textContent = input.value;
    });
  }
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
