const byId = (id) => document.getElementById(id);
const fields = ["endpoint-prefix","endpoint-suffix","token","login","senha","variaveis","workers","rate","max-logs"];
function showMessage(text, error=false) {
  const node = byId("settings-message"); node.textContent = text; node.classList.toggle("error", error);
}
function fill(data) {
  const map = {"endpoint-prefix":"endpoint_prefix","endpoint-suffix":"endpoint_suffix","token":"token","login":"login","senha":"senha","variaveis":"variaveis","workers":"workers","rate":"rate","max-logs":"max_logs"};
  for (const [id,key] of Object.entries(map)) byId(id).value = data[key] ?? "";
  byId("test-first").checked = Boolean(data.teste_primeiro);
  const history = byId("variaveis-history"); history.replaceChildren();
  for (const value of (data.variaveis_historico || [])) {
    const option = document.createElement("option"); option.value = value; history.append(option);
  }
}
async function loadSettings() {
  try {
    const response = await fetch("/api/configuracoes", {cache:"no-store"});
    const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Falha ao carregar.");
    fill(data); showMessage("Configurações carregadas.");
  } catch (error) { showMessage(error.message, true); }
}
byId("save-settings").addEventListener("click", async () => {
  const payload = {
    endpoint_prefix:byId("endpoint-prefix").value, endpoint_suffix:byId("endpoint-suffix").value,
    token:byId("token").value, login:byId("login").value, senha:byId("senha").value,
    variaveis:byId("variaveis").value, workers:byId("workers").value,
    rate:byId("rate").value, max_logs:byId("max-logs").value,
    teste_primeiro:byId("test-first").checked
  };
  const button = byId("save-settings"); button.disabled = true; showMessage("Salvando…");
  try {
    const response = await fetch("/api/configuracoes", {method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Falha ao salvar.");
    fill(data); showMessage("Configurações salvas com proteção DPAPI do Windows.");
  } catch (error) { showMessage(error.message, true); }
  finally { button.disabled = false; }
});
loadSettings();
