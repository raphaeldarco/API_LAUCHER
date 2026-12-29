"""Aplicação web local do DIPJE."""
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.services.extracao import extrair_processos, ler_arquivo
from app.services.configuracoes import load_settings, save_settings
from app.services.cliente_api import ConfiguracaoAPI
from app.services.execucao import gerenciador_execucao

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
MAX_UPLOAD_BYTES = 30 * 1024 * 1024
EXTENSOES_SUPORTADAS = {".xlsx", ".txt", ".docx", ".doc", ".pdf", ".html", ".htm"}

app = FastAPI(title="DIPJE Web", version="0.3.0-dev", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class TextoEntrada(BaseModel):
    texto: str


class ExecucaoEntrada(BaseModel):
    processos: list[str]


class ContinuacaoEntrada(BaseModel):
    confirmar: bool = True


class ConfiguracoesEntrada(BaseModel):
    endpoint_prefix: str = ""
    endpoint_suffix: str = ""
    token: str = ""
    login: str = ""
    senha: str = ""
    variaveis: str = ""
    workers: str = "20"
    rate: str = "0"
    max_logs: str = "20"
    teste_primeiro: bool = False


@app.get("/", include_in_schema=False)
def pagina_inicial() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/configuracoes", include_in_schema=False)
def pagina_configuracoes() -> FileResponse:
    return FileResponse(STATIC_DIR / "settings.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "online", "application": "DIPJE Web", "version": app.version, "mode": "local"}


@app.get("/api/configuracoes")
def api_carregar_configuracoes() -> dict:
    try:
        return load_settings()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Não foi possível carregar as configurações: {exc}") from exc


@app.put("/api/configuracoes")
def api_salvar_configuracoes(entrada: ConfiguracoesEntrada) -> dict:
    try:
        return save_settings(entrada.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Não foi possível salvar as configurações: {exc}") from exc


@app.post("/api/execucao/iniciar")
def api_iniciar_execucao(entrada: ExecucaoEntrada) -> dict:
    try:
        settings = load_settings()
        config = ConfiguracaoAPI(
            endpoint_prefix=settings["endpoint_prefix"],
            endpoint_suffix=settings["endpoint_suffix"],
            token=settings["token"],
            login=settings["login"],
            senha=settings["senha"],
            variaveis=settings["variaveis"],
        )
        return gerenciador_execucao.iniciar(
            entrada.processos, config, int(settings.get("workers") or 20),
            float(settings.get("rate") or 0), bool(settings.get("teste_primeiro")),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Não foi possível iniciar a execução: {exc}") from exc


@app.get("/api/execucao/status")
def api_status_execucao() -> dict:
    return gerenciador_execucao.status()


@app.post("/api/execucao/parar")
def api_parar_execucao() -> dict:
    try:
        return gerenciador_execucao.parar()
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/execucao/continuar")
def api_continuar_execucao(entrada: ContinuacaoEntrada) -> dict:
    try:
        return gerenciador_execucao.continuar(entrada.confirmar)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

@app.post("/api/extrair-texto")
def api_extrair_texto(entrada: TextoEntrada) -> dict:
    processos = extrair_processos(entrada.texto)
    return {"processos": processos, "quantidade": len(processos)}


@app.post("/api/extrair-arquivo")
async def api_extrair_arquivo(arquivo: UploadFile = File(...)) -> dict:
    nome = Path(arquivo.filename or "arquivo").name
    extensao = Path(nome).suffix.lower()
    if extensao not in EXTENSOES_SUPORTADAS:
        raise HTTPException(status_code=400, detail=f"Formato não suportado: {extensao or 'sem extensão'}")

    conteudo = await arquivo.read(MAX_UPLOAD_BYTES + 1)
    if len(conteudo) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="O arquivo excede o limite de 30 MB.")

    temporario = None
    try:
        with NamedTemporaryFile(delete=False, suffix=extensao) as temp:
            temp.write(conteudo)
            temporario = Path(temp.name)
        texto, unidades = ler_arquivo(temporario)
        processos = extrair_processos(texto)
        if not texto.strip():
            mensagem = "Nenhum texto foi extraído. Se for um PDF escaneado, pode exigir OCR."
        elif not processos:
            mensagem = "Nenhum número no padrão CNJ foi encontrado."
        else:
            mensagem = f"{len(processos)} processo(s) único(s) encontrado(s)."
        return {"arquivo": nome, "unidades_lidas": unidades, "processos": processos,
                "quantidade": len(processos), "mensagem": mensagem}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Não foi possível processar o arquivo: {exc}") from exc
    finally:
        if temporario is not None:
            temporario.unlink(missing_ok=True)
