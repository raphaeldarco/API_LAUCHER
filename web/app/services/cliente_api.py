"""Cliente HTTP da API do DIPJE.

Mantém o contrato de requisição utilizado pela versão Desktop, sem acoplar
a comunicação HTTP à interface web ou ao gerenciamento dos workers.
"""
from dataclasses import dataclass
from typing import Any

import requests
from requests.adapters import HTTPAdapter

STATUS_SUCESSO = set(range(200, 300))
TIMEOUT_CONEXAO = 15
TIMEOUT_RESPOSTA = 90
LIMITE_RESPOSTA_LOG = 1000


@dataclass(frozen=True)
class ConfiguracaoAPI:
    endpoint_prefix: str
    endpoint_suffix: str
    token: str
    login: str
    senha: str
    variaveis: str

    @property
    def endpoint(self) -> str:
        return self.endpoint_prefix.strip() + self.endpoint_suffix.strip()


def validar_configuracao_api(config: ConfiguracaoAPI) -> None:
    if not config.endpoint.startswith(("http://", "https://")):
        raise ValueError("O endpoint final deve começar com http:// ou https://.")
    if not config.token.strip():
        raise ValueError("Informe o token de acesso da API.")
    if not config.login.strip():
        raise ValueError("Informe o login.")
    if not config.senha:
        raise ValueError("Informe a senha.")


def criar_sessao() -> requests.Session:
    """Cria uma sessão HTTP reutilizável por um worker."""
    session = requests.Session()
    adapter = HTTPAdapter(pool_connections=2, pool_maxsize=2)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update({"Accept": "application/json"})
    return session


def montar_payload(processo: str, config: ConfiguracaoAPI) -> dict[str, Any]:
    """Monta o JSON exatamente com os campos usados pelo DIPJE Desktop."""
    return {
        "login": config.login,
        "senha": config.senha,
        "numeroProcesso": str(processo),
        "variaveis": config.variaveis,
    }


def enviar_processo(
    session: requests.Session,
    processo: str,
    config: ConfiguracaoAPI,
) -> dict[str, Any]:
    """Envia um processo e devolve um resultado padronizado, inclusive em falhas."""
    headers = {
        "Content-Type": "application/json",
        "token": config.token,
    }
    try:
        response = session.post(
            config.endpoint,
            headers=headers,
            json=montar_payload(processo, config),
            timeout=(TIMEOUT_CONEXAO, TIMEOUT_RESPOSTA),
        )
        texto = response.text or ""
        if len(texto) > LIMITE_RESPOSTA_LOG:
            texto = texto[:LIMITE_RESPOSTA_LOG] + " ...[truncado]"
        sucesso = response.status_code in STATUS_SUCESSO
        return {
            "processo": str(processo),
            "status_http": response.status_code,
            "resultado": "SUCESSO" if sucesso else "ERRO",
            "resposta": texto,
        }
    except requests.RequestException as exc:
        texto = str(exc)
        if len(texto) > LIMITE_RESPOSTA_LOG:
            texto = texto[:LIMITE_RESPOSTA_LOG] + " ...[truncado]"
        return {
            "processo": str(processo),
            "status_http": "CONEXAO",
            "resultado": "ERRO",
            "resposta": texto,
        }
