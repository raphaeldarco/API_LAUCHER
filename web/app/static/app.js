async function verificarBackend() {
  const pill = document.getElementById("connection-pill");
  const label = document.getElementById("connection-label");
  const status = document.getElementById("backend-status");
  try {
    const response = await fetch("/api/health", { cache: "no-store" });
    if (!response.ok) throw new Error("Resposta inválida do servidor");
    const data = await response.json();
    pill.classList.remove("offline"); pill.classList.add("online");
    label.textContent = "Backend local conectado"; status.textContent = "Online";
    document.title = `DIPJE Web · v${data.version}`;
  } catch (error) {
    pill.classList.remove("online"); pill.classList.add("offline");
    label.textContent = "Backend local indisponível"; status.textContent = "Offline";
  }
}

const campoTexto = document.getElementById("raw-text");
const listaProcessos = document.getElementById("process-list");
const contador = document.getElementById("process-count");
const mensagem = document.getElementById("extract-message");
const seletorArquivo = document.getElementById("file-input");
let processosAtuais = [];

function atualizarLista(novos, substituir = false) {
  const base = substituir ? [] : processosAtuais;
  const vistos = new Set(base);
  processosAtuais = [...base];
  for (const processo of novos) {
    if (!vistos.has(processo)) { vistos.add(processo); processosAtuais.push(processo); }
  }
  listaProcessos.value = processosAtuais.join("\n");
  contador.textContent = processosAtuais.length.toLocaleString("pt-BR");
}

function mostrarMensagem(texto, erro = false) {
  mensagem.textContent = texto;
  mensagem.classList.toggle("error", erro);
}

document.getElementById("extract-text-btn").addEventListener("click", async () => {
  try {
    const response = await fetch("/api/extrair-texto", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({texto: campoTexto.value})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Falha na extração.");
    atualizarLista(data.processos);
    mostrarMensagem(`${data.quantidade} processo(s) CNJ encontrado(s) no texto. Total na lista: ${processosAtuais.length}.`);
  } catch (error) { mostrarMensagem(error.message, true); }
});

document.getElementById("file-input").addEventListener("change", async () => {
  const arquivo = seletorArquivo.files[0];
  if (!arquivo) return;
  const dados = new FormData(); dados.append("arquivo", arquivo);
  mostrarMensagem(`Lendo ${arquivo.name}…`);
  try {
    const response = await fetch("/api/extrair-arquivo", {method: "POST", body: dados});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Falha ao ler arquivo.");
    atualizarLista(data.processos);
    mostrarMensagem(`${data.arquivo}: ${data.mensagem} Total na lista: ${processosAtuais.length}.`);
  } catch (error) { mostrarMensagem(error.message, true); }
  finally { seletorArquivo.value = ""; }
});

document.getElementById("clear-text-btn").addEventListener("click", () => {
  campoTexto.value = ""; mostrarMensagem("Texto bruto limpo.");
});
document.getElementById("clear-list-btn").addEventListener("click", () => {
  processosAtuais = []; listaProcessos.value = ""; contador.textContent = "0";
  mostrarMensagem("Lista de processos limpa.");
});
document.getElementById("copy-list-btn").addEventListener("click", async () => {
  if (!processosAtuais.length) { mostrarMensagem("A lista está vazia.", true); return; }
  try { await navigator.clipboard.writeText(processosAtuais.join("\n")); mostrarMensagem("Lista copiada para a área de transferência."); }
  catch (error) { listaProcessos.select(); document.execCommand("copy"); mostrarMensagem("Lista copiada."); }
});

verificarBackend();


// Acesso às configurações da aplicação.
const topbar = document.querySelector(".topbar");
if (topbar && !document.getElementById("settings-link")) {
  const link = document.createElement("a");
  link.id = "settings-link";
  link.href = "/configuracoes";
  link.textContent = "Configurações";
  link.style.cssText = "display:inline-flex;align-items:center;padding:10px 15px;border:1px solid #334155;border-radius:9px;color:#dbeafe;text-decoration:none;font-size:13px;background:#142238;white-space:nowrap";
  topbar.appendChild(link);
}
