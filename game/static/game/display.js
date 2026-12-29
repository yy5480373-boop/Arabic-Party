(() => {
  const root = document.getElementById("display");
  const el = id => document.getElementById(id);
  let state = null, offset = 0, retry = 1000;
  function tick() {
    const round = state && state.round;
    if (!round || !round.deadline) { el("clock").textContent = "—"; return; }
    const seconds = round.revealed ? 0 : Math.max(0, Math.ceil(round.deadline - (Date.now() / 1000 + offset)));
    el("clock").textContent = seconds.toLocaleString("ar-EG") + " ث";
  }
  function render(next) {
    state = next;
    offset = state.server_now - Date.now() / 1000;
    el("players").textContent = state.players.toLocaleString("ar-EG");
    const round = state.round;
    el("category").textContent = round ? round.category : "انتظار السؤال";
    el("question").textContent = round ? round.text : "الهوست هيعرض السؤال قريبًا.";
    el("correct").textContent = round && round.revealed ? "الإجابة الصحيحة " + round.correct : "";
    const recent = el("recent");
    recent.replaceChildren();
    for (const player of state.recent) {
      const card = document.createElement("div");
      card.className = "recent-card";
      const name = document.createElement("strong");
      name.textContent = player.name;
      card.append(name, document.createTextNode(" · " + player.score + " نقطة"));
      recent.append(card);
    }
    if (!state.recent.length) recent.textContent = "لسه مفيش إجابات.";
    tick();
  }
  function connect() {
    const scheme = location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(scheme + "//" + location.host + "/ws/display/" + root.dataset.code + "/");
    socket.onopen = () => { el("connection").textContent = "شاشة العرض متصلة"; retry = 1000; };
    socket.onmessage = event => {
      const message = JSON.parse(event.data);
      if (message.type === "display") render(message.state);
    };
    socket.onclose = () => {
      el("connection").textContent = "الاتصال انقطع. جاري إعادة الاتصال...";
      setTimeout(connect, retry);
      retry = Math.min(retry * 2, 10000);
    };
  }
  setInterval(tick, 200);
  connect();
})();
