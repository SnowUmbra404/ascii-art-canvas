/* Collaborative ASCII Canvas — browser client.
 * Connects over WebSocket, renders the shared grid as a <pre> of <span> cells,
 * sends paints/cursor moves, and shows other users' live cursors. */

(() => {
  const statusEl = document.getElementById("status");
  const canvasEl = document.getElementById("canvas");
  const cursorsEl = document.getElementById("cursors");
  const paletteEl = document.getElementById("palette");
  const brushEl = document.getElementById("brush");
  const membersEl = document.getElementById("members");
  const clearBtn = document.getElementById("clear");

  let ws, you = null, color = "#e6edf3";
  let W = 0, H = 0;
  let chars = [], colors = [];
  let cellW = 9, cellH = 17;          // measured after first render
  let painting = false;

  function connect() {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${proto}://${location.host}/ws`);
    ws.onopen = () => { statusEl.textContent = "● live"; statusEl.className = "ok"; };
    ws.onclose = () => {
      statusEl.textContent = "reconnecting…"; statusEl.className = "";
      setTimeout(connect, 1500);
    };
    ws.onmessage = (e) => handle(JSON.parse(e.data));
  }

  function handle(msg) {
    switch (msg.type) {
      case "init":
        you = msg.you; color = you.color;
        buildPalette(msg.palette);
        initGrid(msg.canvas);
        renderMembers(msg.members);
        break;
      case "paint":
        setCell(msg.x, msg.y, msg.char, msg.color);
        break;
      case "clear":
        for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) setCell(x, y, " ", "#e6edf3");
        break;
      case "members":
        renderMembers(msg.members);
        break;
      case "cursor":
        showCursor(msg);
        break;
    }
  }

  function initGrid(snap) {
    W = snap.width; H = snap.height;
    chars = Array.from({ length: H }, () => Array(W).fill(" "));
    colors = Array.from({ length: H }, () => Array(W).fill("#e6edf3"));
    for (const [x, y, ch, col] of snap.cells) { chars[y][x] = ch; colors[y][x] = col; }
    renderAll();
  }

  function renderAll() {
    let html = "";
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        html += `<span data-x="${x}" data-y="${y}" style="color:${colors[y][x]}">` +
                escapeHtml(chars[y][x]) + `</span>`;
      }
      html += "\n";
    }
    canvasEl.innerHTML = html;
    const first = canvasEl.querySelector("span");
    if (first) { cellW = first.offsetWidth; cellH = first.offsetHeight; }
  }

  function setCell(x, y, ch, col) {
    if (y < 0 || y >= H || x < 0 || x >= W) return;
    chars[y][x] = ch; colors[y][x] = col;
    const span = canvasEl.querySelector(`span[data-x="${x}"][data-y="${y}"]`);
    if (span) { span.textContent = ch === " " ? " " : ch; span.style.color = col; }
  }

  function escapeHtml(c) {
    return c === " " ? " " : c.replace(/[&<>"]/g, (m) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[m]));
  }

  function buildPalette(palette) {
    paletteEl.innerHTML = "";
    palette.forEach((c, i) => {
      const s = document.createElement("div");
      s.className = "swatch" + (c === color ? " active" : "");
      s.style.background = c;
      s.onclick = () => {
        color = c;
        [...paletteEl.children].forEach(el => el.classList.remove("active"));
        s.classList.add("active");
      };
      paletteEl.appendChild(s);
    });
  }

  function renderMembers(members) {
    membersEl.innerHTML = members.map(m =>
      `<span style="color:${m.color}">●</span> ${m.name}`).join("  ");
  }

  function showCursor(msg) {
    let el = document.getElementById("cur-" + msg.id);
    if (!el) {
      el = document.createElement("div");
      el.id = "cur-" + msg.id;
      el.className = "remote-cursor";
      cursorsEl.appendChild(el);
    }
    el.style.background = msg.color;
    el.style.color = "#0d1117";
    el.textContent = msg.name;
    el.style.left = (msg.x * cellW) + "px";
    el.style.top = (msg.y * cellH) + "px";
    clearTimeout(el._t);
    el._t = setTimeout(() => el.remove(), 4000);
  }

  // --- input ---------------------------------------------------------------
  function cellFromEvent(e) {
    const rect = canvasEl.getBoundingClientRect();
    const x = Math.floor((e.clientX - rect.left - 10) / cellW);
    const y = Math.floor((e.clientY - rect.top - 10) / cellH);
    return { x, y };
  }

  function paintAt(x, y) {
    if (y < 0 || y >= H || x < 0 || x >= W) return;
    const ch = (brushEl.value || "#")[0];
    setCell(x, y, ch, color);
    send({ type: "paint", x, y, char: ch, color });
  }

  function send(msg) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(msg)); }

  canvasEl.addEventListener("mousedown", (e) => {
    painting = true; const { x, y } = cellFromEvent(e); paintAt(x, y);
  });
  canvasEl.addEventListener("mousemove", (e) => {
    const { x, y } = cellFromEvent(e);
    send({ type: "cursor", x, y });
    if (painting) paintAt(x, y);
  });
  window.addEventListener("mouseup", () => { painting = false; });
  clearBtn.addEventListener("click", () => send({ type: "clear" }));

  connect();
})();
