"""Gerenciador concorrente de execuções do DIPJE Web.

A execução é mantida em memória nesta etapa. Nenhuma credencial é incluída
nas respostas de status ou nos logs.
"""
from collections import deque
from datetime import datetime
import threading
import time
from typing import Any

from app.services.cliente_api import (
    ConfiguracaoAPI, criar_sessao, enviar_processo, validar_configuracao_api,
)

ESTADOS = {
    "PRONTO", "EXECUTANDO", "PARANDO", "AGUARDANDO CONFIRMAÇÃO",
    "CONCLUÍDO", "PARADO",
}


class GerenciadorExecucao:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._rate_lock = threading.Lock()
        self._pendentes: deque[str] = deque()
        self._config: ConfiguracaoAPI | None = None
        self._workers_configurados = 0
        self._rate = 0.0
        self._ultimo_request = 0.0
        self._parar = False
        self._teste_primeiro = False
        self._primeiro_enviado = False
        self._threads: list[threading.Thread] = []
        self._ativos = 0
        self._estado = "PRONTO"
        self._total = 0
        self._concluidos = 0
        self._sucessos = 0
        self._falhas = 0
        self._inicio: float | None = None
        self._resultados: list[dict[str, Any]] = []
        self._erros: list[dict[str, Any]] = []
        self._logs: deque[str] = deque(maxlen=500)

    def _log(self, mensagem: str) -> None:
        self._logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {mensagem}")

    def iniciar(self, processos: list[str], config: ConfiguracaoAPI,
                workers: int, rate: float, teste_primeiro: bool) -> dict:
        validar_configuracao_api(config)
        if not 1 <= workers <= 500:
            raise ValueError("Workers deve estar entre 1 e 500.")
        if not 0 <= rate <= 10000:
            raise ValueError("Rate limit deve estar entre 0 e 10000 requisições por segundo.")
        unicos = list(dict.fromkeys(str(p).strip() for p in processos if str(p).strip()))
        if not unicos:
            raise ValueError("Nenhum processo foi informado.")
        with self._lock:
            if self._estado in {"EXECUTANDO", "PARANDO", "AGUARDANDO CONFIRMAÇÃO"}:
                raise ValueError("Já existe uma execução ativa ou aguardando confirmação.")
            self._pendentes = deque(unicos)
            self._config = config
            self._workers_configurados = workers
            self._rate = rate
            self._ultimo_request = 0.0
            self._parar = False
            self._teste_primeiro = bool(teste_primeiro)
            self._primeiro_enviado = False
            self._ativos = 0
            self._total = len(unicos)
            self._concluidos = self._sucessos = self._falhas = 0
            self._inicio = time.time()
            self._resultados = []
            self._erros = []
            self._logs.clear()
            self._estado = "EXECUTANDO"
            self._log(f"Execução iniciada com {len(unicos)} processo(s).")
            quantidade = 1 if self._teste_primeiro else workers
            self._iniciar_workers(quantidade)
            return self.status()

    def _iniciar_workers(self, quantidade: int) -> None:
        for numero in range(1, quantidade + 1):
            thread = threading.Thread(target=self._worker, args=(numero,),
                                      name=f"DIPJE-Web-Worker-{numero}", daemon=True)
            self._threads.append(thread)
            thread.start()

    def _aguardar_rate(self) -> None:
        if self._rate <= 0:
            return
        intervalo = 1.0 / self._rate
        while True:
            with self._rate_lock:
                agora = time.monotonic()
                espera = intervalo - (agora - self._ultimo_request)
                if espera <= 0:
                    self._ultimo_request = agora
                    return
            time.sleep(min(espera, 0.2))

    def _worker(self, numero: int) -> None:
        with self._lock:
            self._ativos += 1
        session = criar_sessao()
        try:
            while True:
                with self._lock:
                    if self._parar or not self._pendentes:
                        break
                    processo = self._pendentes.popleft()
                inicio_item = time.perf_counter()
                try:
                    self._aguardar_rate()
                    with self._lock:
                        if self._parar:
                            self._pendentes.appendleft(processo)
                            break
                    resposta = enviar_processo(session, processo, self._config)
                except Exception as exc:
                    resposta = {"processo": processo, "status_http": "ERRO_INTERNO",
                                "resultado": "ERRO", "resposta": str(exc)[:1000]}
                registro = {
                    "data_hora": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                    "worker": numero, **resposta,
                    "duracao_s": round(time.perf_counter() - inicio_item, 3),
                }
                with self._lock:
                    self._resultados.append(registro)
                    self._concluidos += 1
                    if registro["resultado"] == "SUCESSO":
                        self._sucessos += 1
                    else:
                        self._falhas += 1
                        self._erros.append(registro.copy())
                    self._log(f"[{registro['status_http']}] {registro['resultado']} | {processo}")
                    if self._teste_primeiro and not self._primeiro_enviado:
                        self._primeiro_enviado = True
                        self._parar = True
                        break
        finally:
            session.close()
            with self._lock:
                self._ativos -= 1
                if self._ativos == 0:
                    if self._teste_primeiro and self._primeiro_enviado and self._pendentes:
                        self._estado = "AGUARDANDO CONFIRMAÇÃO"
                        self._log("Primeiro processo enviado; aguardando decisão do usuário.")
                    elif self._parar and self._pendentes:
                        self._estado = "PARADO"
                        self._log(f"Execução parada; {len(self._pendentes)} processo(s) pendente(s).")
                    else:
                        self._estado = "CONCLUÍDO"
                        self._log("Execução concluída.")

    def parar(self) -> dict:
        with self._lock:
            if self._estado != "EXECUTANDO":
                raise ValueError("Não há execução em andamento para parar.")
            self._parar = True
            self._estado = "PARANDO"
            self._log("Parada solicitada; envios já iniciados serão concluídos.")
            if self._ativos == 0:
                self._estado = "PARADO"
            return self.status()

    def continuar(self, confirmar_primeiro: bool = True) -> dict:
        with self._lock:
            if self._estado != "AGUARDANDO CONFIRMAÇÃO":
                raise ValueError("A execução não está aguardando confirmação.")
            if not confirmar_primeiro:
                self._estado = "PARADO"
                self._log("Continuação recusada; processos restantes preservados.")
                return self.status()
            self._teste_primeiro = False
            self._parar = False
            self._estado = "EXECUTANDO"
            self._log("Usuário confirmou; iniciando os workers restantes.")
            self._iniciar_workers(self._workers_configurados)
            return self.status()

    def status(self) -> dict:
        with self._lock:
            decorrido = max(0.0, time.time() - self._inicio) if self._inicio else 0.0
            return {
                "estado": self._estado,
                "total": self._total,
                "concluidos": self._concluidos,
                "sucessos": self._sucessos,
                "falhas": self._falhas,
                "pendentes": len(self._pendentes),
                "workers_ativos": self._ativos,
                "workers_configurados": self._workers_configurados,
                "percentual": round(self._concluidos / self._total * 100, 2) if self._total else 0,
                "duracao_s": round(decorrido, 2),
                "resultados": list(self._resultados),
                "erros": list(self._erros),
                "logs": list(self._logs),
            }


gerenciador_execucao = GerenciadorExecucao()
