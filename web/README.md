# DIPJE Web (local)

Primeira estrutura da versão web local do DIPJE.

> Esta pasta inicia a nova interface web. O aplicativo desktop original (`API_Dipje.py`) permanece preservado na raiz e não é alterado por esta etapa.

## Requisitos

- Windows 10/11
- Python 3.10 ou superior
- Acesso à internet somente quando o DIPJE precisar consultar a API externa

## Executar em desenvolvimento

No PowerShell, a partir da raiz do repositório:

```powershell
cd web
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run_web.py
```

O navegador será aberto em http://127.0.0.1:8000.

Para encerrar, pressione Ctrl+C no terminal.

## Arquitetura planejada

- `app/main.py`: aplicação FastAPI local e rotas HTTP.
- `app/static/`: interface HTML, CSS e JavaScript.
- `app/core/`: configurações e serviços compartilhados.
- `app/services/`: extração de arquivos, processamento CNJ, workers, relatórios e persistência.
- `run_web.py`: inicializador local.

## Princípios da migração

1. Manter o código desktop original intacto.
2. Reaproveitar e adaptar a lógica de negócio existente, sem alterar regras funcionais.
3. Separar a lógica de processamento dos controles de interface Tkinter.
4. Executar inicialmente apenas em `127.0.0.1`; não expor a aplicação à rede.
5. Preservar os formatos suportados, o rate limit, os workers, o teste do primeiro processo, a parada segura, a retomada, o reprocessamento e os relatórios.
6. Não enviar tokens, senhas ou credenciais para o JavaScript. As credenciais devem permanecer no backend local e ser protegidas no armazenamento.

## Estado desta etapa

A estrutura inicial do servidor local e da interface foi criada. As funcionalidades do DIPJE ainda serão integradas por etapas e deverão ser validadas contra a versão desktop antes de substituir qualquer uso dela.
