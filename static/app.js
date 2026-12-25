// Painel de reservas — Jiquitaia

// >>> IMAGEM DO BONECO: para trocar, envie o novo arquivo para static/img/
// >>> e mude SÓ o nome abaixo (maiúsculas e minúsculas fazem diferença).
const SPRITE_BONECO = "/static/img/boneco-3d.png";

const estado = {
  cfg: null,
  data: null,
  periodo: "almoco",
  periodoPorData: {},
  dados: null,
  acomodando: null,
};

const $ = (s) => document.querySelector(s);
const DIAS = ["domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"];
const MODO_CALIBRAR = new URLSearchParams(location.search).has("calibrar");

const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const BONECO = '<svg class="boneco ATIVO" viewBox="0 0 10 16" fill="currentColor"><circle cx="5" cy="3" r="2.6"/><path d="M1 15.5V10a4 4 0 0 1 8 0v5.5z"/></svg>';
const bonecos = (qtd, cls) => BONECO.replace("ATIVO", cls).repeat(Math.max(qtd, 0));

async function api(url, opcoes = {}) {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opcoes,
    body: opcoes.body ? JSON.stringify(opcoes.body) : undefined,
  });
  const json = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(json.erro || `Erro ${resp.status}`);
  return json;
}
const post = (url, body = {}) => api(url, { method: "POST", body });

let avisoTimer;
function avisar(msg, ok = false) {
  const el = $("#aviso");
  if (!el) return;
  el.textContent = msg;
  el.className = "aviso" + (ok ? " ok" : "");
  el.hidden = false;
  clearTimeout(avisoTimer);
  avisoTimer = setTimeout(() => (el.hidden = true), 4500);
}

async function acao(fn, msgOk) {
  try {
    await fn();
    if (msgOk) avisar(msgOk, true);
  } catch (e) {
    avisar(e.message);
  }
  await carregar();
}

function somarDias(iso, n) {
  const d = new Date(iso + "T12:00:00");
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
}
const diaSemana = (iso) => new Date(iso + "T12:00:00").getDay();

function mudarData(iso) {
  estado.data = iso;
  estado.periodo = estado.periodoPorData[iso] || "almoco";
  estado.acomodando = null;
  carregar();
}

function mudarPeriodo(p) {
  estado.periodo = p;
  estado.periodoPorData[estado.data] = p;
  estado.acomodando = null;
  carregar();
}

async function carregar() {
  try {
    estado.dados = await api(`/api/estado?data=${estado.data}&periodo=${estado.periodo}`);
  } catch (e) {
    avisar(e.message);
    return;
  }
  estado.periodo = estado.dados.periodo;
  if (estado.acomodando) {
    const todas = [...estado.dados.fila, ...estado.dados.confirmados];
    estado.acomodando = todas.find((r) => r.id === estado.acomodando.id) || null;
  }
  desenharTopo();
  desenharFila();
  desenharMapa();
  desenharConfirmados();
}

function desenharTopo() {
  const d = estado.dados;
  const hoje = estado.cfg.hoje;

  $("#data").value = estado.data;
  $("#dia-semana").textContent = DIAS[diaSemana(estado.data)];
  document.querySelectorAll("#atalhos-data button").forEach((b) => {
    b.classList.toggle("ativo", somarDias(hoje, +b.dataset.atalho) === estado.data);
  });

  $("#periodos").innerHTML = Object.entries(estado.cfg.periodos).map(([id, p]) => {
    const disp = d.periodos_disponiveis.includes(id);
    return `<button data-periodo="${id}" class="${id === estado.periodo ? "ativo" : ""}"
      ${disp ? "" : "disabled title='Domingo só tem almoço'"}>${p.nome}</button>`;
  }).join("");

  const p = estado.cfg.periodos[estado.periodo];
  $("#janela").innerHTML = `Janela ${p.janela_inicio}–${p.janela_fim}` +
    (d.janela_expirada ? ` · <span style="color:var(--vermelho)">encerrada</span>` : "");

  const pctOcup = Math.min((d.ocupados / d.limite) * 100, 100);
  const pctPend = Math.min((d.pendentes_pessoas / d.limite) * 100, 100 - pctOcup);
  $("#barra-ocupado").style.width = pctOcup + "%";
  $("#barra-pendente").style.width = pctPend + "%";
  const barra = $(".barra");
  barra.classList.toggle("alerta", pctOcup >= 80 && pctOcup < 100);
  barra.classList.toggle("cheio", pctOcup >= 100);

  const restam = Math.max(d.limite - d.ocupados, 0);
  $("#ocup-numeros").textContent = `${d.ocupados} / ${d.limite} lugares`;
  $("#ocup-legenda").textContent =
    `Teto ${Math.round(estado.cfg.teto * 100)}% de ${d.capacidade} lugares · restam ${restam}` +
    (d.pendentes_pessoas ? ` · ${d.pendentes_pessoas} pessoa(s) na fila` : "");

  $("#sel-horario").innerHTML = p.horarios.map((h) => `<option>${h}</option>`).join("");
  $("#rodape").textContent = `Reservas · ${estado.cfg.banco}`;
}

function desenharFila() {
  const fila = estado.dados.fila;
  $("#fila-contador").textContent = fila.length;
  $("#aba-fila").textContent = fila.length || "";
  if (!fila.length) {
    $("#fila").innerHTML = `<div class="vazio">Nenhum pedido pendente.<br>Use “Gerar pedido de teste” ou “+ Novo pedido”.</div>`;
    return;
  }
  $("#fila").innerHTML = fila.map((r) => `
    <div class="pedido ${estado.acomodando?.id === r.id ? "selecionado" : ""}">
      <div class="nome">${esc(r.nome)}
        ${r.origem === "teste" ? '<span class="tag teste">teste</span>' : ""}
        ${r.atrasada ? '<span class="tag atrasada">janela encerrada</span>' : ""}
      </div>
      <div class="pessoas">${r.pessoas}<small>p</small></div>
      <div class="info">🕛 ${esc(r.horario)}${r.telefone ? " · " + esc(r.telefone) : ""}${r.observacao ? " · " + esc(r.observacao) : ""}</div>
      <div class="acoes">
        <button class="btn primario" data-acao="acomodar" data-id="${r.id}">
          ${estado.acomodando?.id === r.id ? "Escolha a mesa…" : "Acomodar"}</button>
        <button class="btn" data-acao="aprovar" data-id="${r.id}">Aprovar</button>
        <button class="btn perigo" data-acao="recusar" data-id="${r.id}">✕</button>
      </div>
    </div>`).join("");
}

function mesaCabe(mesa, ocupante) {
  const r = estado.acomodando;
  if (!r) return false;
  const livre = !ocupante || ocupante.id === r.id;
  return livre && r.pessoas <= (mesa.maximo || mesa.lugares);
}

function desenharPino3D(mesa) {
  const oc = estado.dados.mesas[mesa.id];
  const pode = mesaCabe(mesa, oc);
  const classes = ["pino-mesa"];
  if (oc) classes.push("ocupada");
  if (pode) classes.push("cabe");

  const cap = mesa.maximo ? `${mesa.lugares}–${mesa.maximo}p` : `${mesa.lugares}p`;
  let conteudo = "";
  if (oc) {
    conteudo = `<div class="pino-topo"><span class="pino-nome">${esc(oc.nome)}</span></div>`;
  } else if (pode) {
    conteudo = `<div class="pino-topo">+ Sentar</div>`;
  }

  // Bonecos 3D escalados em cqw, ancorados nos pés e com profundidade (z-index por y)
  const assentos = oc
    ? (mesa.cadeiras || []).slice(0, oc.pessoas).map(([cx, cy], idx) => {
        const espelhar = cx > mesa.x ? "espelhado" : "";
        const z = Math.round(cy * 10);
        return `<img class="boneco-cadeira ${espelhar}" src="${SPRITE_BONECO}" alt="Cliente sentado" style="left:${cx}%;top:${cy}%;z-index:${z};animation-delay:${idx * 60}ms">`;
      }).join("")
    : "";

  return `${assentos}<button type="button" class="${classes.join(" ")}" data-mesa="${esc(mesa.id)}"
      style="left:${mesa.x}%;top:${mesa.y}%"
      title="${esc(mesa.nome)} · ${cap}">
    ${conteudo}
  </button>`;
}

function desenharCardMontagem(mesa) {
  const oc = estado.dados.mesas[mesa.id];
  const classes = ["mesa-mini"];
  if (oc) classes.push("ocupada");
  if (mesaCabe(mesa, oc)) classes.push("cabe");

  return `<button type="button" class="${classes.join(" ")}" data-mesa="${esc(mesa.id)}">
    <b>${esc(mesa.nome)}</b> (${mesa.lugares}p)
    ${oc ? `<span class="mini-oc">· ${esc(oc.nome)} (${oc.pessoas}p)</span>` : `<span class="mini-livre">· livre</span>`}
  </button>`;
}

function desenharMapa() {
  const mapa = $("#mapa");
  mapa.classList.toggle("modo-acomodar", !!estado.acomodando);
  const dica = $("#dica-mapa");
  if (MODO_CALIBRAR) {
    dica.innerHTML = "<b>MODO CALIBRAR ATIVO:</b> clique em cada cadeira da maquete para ver o [x, y].";
    dica.classList.add("ativa");
  } else if (estado.acomodando) {
    const r = estado.acomodando;
    dica.innerHTML = `Acomodando <b>${esc(r.nome)} (${r.pessoas}p)</b> — toque numa mesa verde · <a href="#" id="cancelar-sel">cancelar</a>`;
    dica.classList.add("ativa");
  } else {
    dica.innerHTML = "Toque em <b>Acomodar</b> num pedido e depois na mesa do Salão 1.";
    dica.classList.remove("ativa");
  }

  const salao1 = estado.cfg.saloes.find((s) => s.id === "salao1");
  const outros = estado.cfg.saloes.filter((s) => s.id !== "salao1");

  mapa.innerHTML = `
    <div class="palco-3d-wrap">
      <div class="palco-3d-header">
        <span class="salao-nome">Salão 1</span>
        <span class="tag-ativo">${MODO_CALIBRAR ? "Calibrando…" : "Ativo · Maquete 3D"}</span>
      </div>
      <div class="palco-3d" id="palco-3d">
        <img class="fundo" src="${esc(salao1.imagem_3d)}" alt="Salão 1 Jiquitaia">
        ${salao1.mesas.map(desenharPino3D).join("")}
      </div>
    </div>

    <div class="outros-saloes">
      ${outros.map((s) => `
        <div class="bloco-montagem">
          <div class="bloco-montagem-topo">
            <strong>${esc(s.nome)}</strong>
            <span class="tag-montagem">Em montagem</span>
          </div>
          <div class="lista-mini-mesas">
            ${s.mesas.map(desenharCardMontagem).join("")}
          </div>
        </div>
      `).join("")}
    </div>
  `;

  if (MODO_CALIBRAR) {
    const palco = $("#palco-3d");
    palco.addEventListener("click", (e) => {
      const r = palco.getBoundingClientRect();
      const x = ((e.clientX - r.left) / r.width * 100).toFixed(1);
      const y = ((e.clientY - r.top) / r.height * 100).toFixed(1);
      palco.insertAdjacentHTML("beforeend",
        `<span style="position:absolute;left:${x}%;top:${y}%;transform:translate(-50%,-50%);background:#dc2626;color:#fff;font-size:10px;font-weight:700;padding:1px 4px;border-radius:4px;z-index:9999;pointer-events:none">[${x}, ${y}]</span>`);
      console.log(`[${x}, ${y}]`);
    });
  }
}

function desenharConfirmados() {
  const lista = estado.dados.confirmados;
  $("#conf-contador").textContent = lista.length;
  $("#aba-conf").textContent = lista.length || "";
  if (!lista.length) {
    $("#lista-confirmados").innerHTML = `<tr><td colspan="6" class="vazio">Ninguém confirmado neste período ainda.</td></tr>`;
    return;
  }
  const nomeMesa = (id) => estado.cfg.saloes.flatMap((s) => s.mesas || []).find((m) => m.id === id)?.nome;
  $("#lista-confirmados").innerHTML = lista.map((r) => `
    <tr>
      <td>${esc(r.horario)}</td>
      <td>${esc(r.nome)} ${r.atrasada ? '<span class="tag atrasada">não chegou</span>' : ""}</td>
      <td>${bonecos(r.pessoas, "ativo")} ${r.pessoas}</td>
      <td>${r.mesa ? esc(nomeMesa(r.mesa) || r.mesa) : "—"}</td>
      <td><span class="status ${r.status}">${r.status === "acomodado" ? "Acomodado" : "Confirmado"}</span></td>
      <td>
        ${r.status === "confirmado"
          ? `<button class="btn pequeno primario" data-acao="acomodar" data-id="${r.id}">Acomodar</button>`
          : `<button class="btn pequeno" data-acao="liberar" data-id="${r.id}">Tirar da mesa</button>`}
        <button class="btn pequeno perigo" data-acao="cancelar" data-id="${r.id}">Cancelar</button>
      </td>
    </tr>`).join("");
}

function reservaPorId(id) {
  return [...estado.dados.fila, ...estado.dados.confirmados].find((r) => r.id === id);
}

document.addEventListener("click", (ev) => {
  if (MODO_CALIBRAR && ev.target.closest("#palco-3d")) return;

  const btn = ev.target.closest("[data-acao]");
  if (btn) {
    const id = +btn.dataset.id;
    const r = reservaPorId(id);
    switch (btn.dataset.acao) {
      case "acomodar":
        estado.acomodando = estado.acomodando?.id === id ? null : r;
        desenharFila(); desenharMapa();
        if (estado.acomodando && ehCelular()) mudarAba("saloes");
        return;
      case "aprovar":
        return acao(() => post(`/api/reservas/${id}/aprovar`), `${r.nome} confirmado.`);
      case "recusar":
        if (!confirm(`Recusar o pedido de ${r.nome}?`)) return;
        return acao(() => post(`/api/reservas/${id}/recusar`), `Pedido de ${r.nome} recusado.`);
      case "cancelar":
        if (!confirm(`Cancelar a reserva de ${r.nome}?`)) return;
        return acao(() => post(`/api/reservas/${id}/recusar`), `Reserva de ${r.nome} cancelada.`);
      case "liberar":
        return acao(() => post(`/api/reservas/${id}/liberar`), `${r.nome} saiu da mesa (segue confirmado).`);
    }
  }

  const mesaEl = ev.target.closest("[data-mesa]");
  if (mesaEl && estado.acomodando) {
    const r = estado.acomodando;
    const mesa = mesaEl.dataset.mesa;
    estado.acomodando = null;
    return acao(() => post(`/api/reservas/${r.id}/acomodar`, { mesa }), `${r.nome} acomodado(a).`);
  }

  if (ev.target.id === "cancelar-sel") {
    ev.preventDefault();
    estado.acomodando = null;
    desenharFila(); desenharMapa();
    return;
  }

  const aba = ev.target.closest("[data-aba]");
  if (aba && aba.tagName === "BUTTON") return mudarAba(aba.dataset.aba);

  const per = ev.target.closest("[data-periodo]");
  if (per && !per.disabled) return mudarPeriodo(per.dataset.periodo);

  const at = ev.target.closest("[data-atalho]");
  if (at) return mudarData(somarDias(estado.cfg.hoje, +at.dataset.atalho));
});

document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape" && estado.acomodando) {
    estado.acomodando = null;
    desenharFila(); desenharMapa();
  }
});

$("#data").addEventListener("change", (ev) => ev.target.value && mudarData(ev.target.value));

$("#btn-teste").addEventListener("click", () =>
  acao(() => post("/api/reservas/teste", { data: estado.data, periodo: estado.periodo }), "Pedido de teste criado."));

$("#form-pedido").addEventListener("submit", (ev) => {
  ev.preventDefault();
  const f = new FormData(ev.target);
  acao(async () => {
    await post("/api/reservas", {
      ...Object.fromEntries(f), data: estado.data, periodo: estado.periodo,
    });
    ev.target.reset();
  }, "Pedido adicionado à fila.");
});

const ehCelular = () => window.matchMedia("(max-width: 760px)").matches;

function mudarAba(nome) {
  document.body.dataset.aba = nome;
  document.querySelectorAll(".abas button").forEach((b) =>
    b.classList.toggle("ativo", b.dataset.aba === nome));
  window.scrollTo({ top: 0 });
}

(async function iniciar() {
  estado.cfg = await api("/api/config");
  estado.data = estado.cfg.hoje;
  mudarAba(document.body.dataset.aba || "saloes");
  await carregar();
  if (!MODO_CALIBRAR) setInterval(carregar, 30000);
})();
