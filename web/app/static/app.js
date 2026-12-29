async function verificarBackend() {
  const pill = document.getElementById("connection-pill");
  const label = document.getElementById("connection-label");
  const status = document.getElementById("backend-status");

  try {
    const response = await fetch("/api/health", { cache: "no-store" });
    if (!response.ok) throw new Error("Resposta inválida do servidor");
    const data = await response.json();

    pill.classList.remove("offline");
    pill.classList.add("online");
    label.textContent = "Backend local conectado";
    status.textContent = "Online";
    document.title = `DIPJE Web · v${data.version}`;
  } catch (error) {
    pill.classList.remove("online");
    pill.classList.add("offline");
    label.textContent = "Backend local indisponível";
    status.textContent = "Offline";
  }
}

verificarBackend();
