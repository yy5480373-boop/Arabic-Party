(() => {
  const root = document.getElementById("party");
  if (!root) return;
  const el = id => document.getElementById(id);
  const host = !!el("host-panel");
  let socket, state = null, currentId = null, offset = 0, retry = 1000;
  for (let n = 1; n <= 10; n++) {
    const option = document.createElement("option");
    option.value = n;
    option.textContent = n.toLocaleString("ar-EG");
    el("confidence").append(option);
  }
  el("confidence").value = "5";

  function send(payload) {
    if (socket.readyState !== WebSocket.OPEN) return;
    el("error").hidden = true;
    socket.send(JSON.stringify(payload));
  }
  function tick() {
    const round = state && state.round;
    if (!round || round.revealed || !round.deadline) {
      el("timer").textContent = "";
      return;
    }
    const seconds = Math.max(0, Math.ceil(round.deadline - (Date.now() / 1000 + offset)));
    el("timer").textContent = seconds ? "الوقت المتبقي " + seconds.toLocaleString("ar-EG") + " ثانية" : "انتهى وقت الإجابة.";
    for (const button of el("options").querySelectorAll("button")) button.disabled = !seconds;
  }
  function render(next) {
    state = next;
    offset = state.server_now - Date.now() / 1000;
    const round = state.round;
    if (host && !el("category").options.length) {
      for (const [value, label] of state.categories) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = label;
        el("category").append(option);
      }
    }
    const id = round ? round.id : null;
    if (id !== currentId) {
      currentId = id;
      el("confidence").value = "5";
      el("options").replaceChildren();
      if (round) for (const option of round.options) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = option;
        button.onclick = () => send({type: "answer", round_id: id, text: option,
                                     confidence: Number(el("confidence").value)});
        el("options").append(button);
      }
    }
    el("round-category").textContent = round ? round.category : "انتظار السؤال";
    el("prompt").textContent = "تابع السؤال على شاشة العرض";
    el("answer-count").textContent = round ? "الإجابات المسجلة " + round.count : "";
    el("answer-form").hidden = !round || round.revealed || round.answered;
    el("result").textContent = !round ? "" : round.revealed
      ? "الإجابة الصحيحة " + round.correct + (round.my_points === null ? "" :
          " | نقاطك " + (round.my_points > 0 ? "+" : "") + round.my_points)
      : round.answered ? "إجابتك اتسجلت. استنى الكشف." : "";
    el("scores").replaceChildren();
    for (const player of state.scores) {
      const item = document.createElement("li");
      item.textContent = player.name + (player.host ? " · هوست" : "") + " — " + player.score + " نقطة";
      el("scores").append(item);
    }
    if (host) {
      el("open").disabled = !!round && !round.revealed;
      el("reveal").disabled = !round || round.revealed;
      el("judging").hidden = !round || !round.revealed;
      const list = el("judgment-list");
      list.replaceChildren();
      for (const answer of (round && round.answers || [])) {
        const row = document.createElement("div");
        row.className = "judge";
        const label = document.createElement("p");
        label.textContent = answer.name + " · " + answer.text + " · ثقة " + answer.confidence + " · نقاط " + answer.points;
        row.append(label);
        for (const [correct, title] of [[true, "اعتبرها صح"], [false, "اعتبرها غلط"]]) {
          const button = document.createElement("button");
          button.textContent = title;
          button.disabled = correct ? answer.points > 0 : answer.points < 0;
          button.onclick = () => send({type: "judge", answer_id: answer.id, correct});
          row.append(button);
        }
        list.append(row);
      }
    }
    tick();
  }
  if (host) {
    el("open").onclick = () => send({type: "open", category: el("category").value});
    el("reveal").onclick = () => send({type: "reveal"});
  }
  function connect() {
    const scheme = location.protocol === "https:" ? "wss:" : "ws:";
    socket = new WebSocket(scheme + "//" + location.host + "/ws/room/" + root.dataset.code + "/");
    socket.onopen = () => { el("connection").textContent = "متصل بالغرفة"; retry = 1000; };
    socket.onmessage = event => {
      const message = JSON.parse(event.data);
      if (message.type === "state") render(message.state);
      if (message.type === "error") {
        el("error").textContent = message.message;
        el("error").hidden = false;
      }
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
