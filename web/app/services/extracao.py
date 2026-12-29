"""Serviços de leitura de arquivos e extração CNJ do DIPJE Web.

A regra de extração reproduz a versão Desktop: identifica o padrão CNJ,
formata os 20 dígitos e elimina duplicados preservando a ordem.
"""
from pathlib import Path
import re

PADRAO_CNJ = re.compile(
    r"(?<![A-Za-z0-9])\d{7}[-.\s]?\d{2}[-.\s]?\d{4}[-.\s]?\d[-.\s]?\d{2}[-.\s]?\d{4}(?![A-Za-z0-9])"
)


def formatar_numero_cnj(numero: str) -> str:
    digitos = re.sub(r"\D", "", numero)
    return f"{digitos[:7]}-{digitos[7:9]}.{digitos[9:13]}.{digitos[13]}.{digitos[14:16]}.{digitos[16:20]}"


def extrair_processos(texto: str) -> list[str]:
    encontrados = [formatar_numero_cnj(item) for item in PADRAO_CNJ.findall(texto or "")]
    return list(dict.fromkeys(encontrados))


def ler_arquivo(caminho: str | Path) -> tuple[str, int]:
    caminho = Path(caminho)
    ext = caminho.suffix.lower().lstrip(".")

    if ext == "xlsx":
        import pandas as pd
        planilhas = pd.read_excel(caminho, sheet_name=None, dtype=str)
        blocos = []
        for nome, df in planilhas.items():
            if df is None or df.empty:
                continue
            blocos.extend([f"\n--- PLANILHA: {nome} ---\n", df.fillna("").to_string(index=False, header=False)])
        return "\n".join(blocos), len(planilhas)

    if ext == "txt":
        return caminho.read_text(encoding="utf-8", errors="ignore"), 1

    if ext == "docx":
        import docx
        documento = docx.Document(caminho)
        partes = [p.text for p in documento.paragraphs if p.text]
        for tabela in documento.tables:
            for linha in tabela.rows:
                partes.append(" | ".join(c.text for c in linha.cells))
        return "\n".join(partes), 1

    if ext == "doc":
        try:
            import win32com.client
        except ImportError as exc:
            raise RuntimeError("Para ler arquivos .doc, instale pywin32 e tenha o Microsoft Word instalado.") from exc
        word = documento = None
        try:
            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            documento = word.Documents.Open(str(caminho.resolve()), ReadOnly=True)
            return documento.Content.Text, 1
        finally:
            if documento is not None:
                try:
                    documento.Close(False)
                except Exception:
                    pass
            if word is not None:
                try:
                    word.Quit()
                except Exception:
                    pass

    if ext == "pdf":
        import pypdf
        reader = pypdf.PdfReader(str(caminho))
        texto = "\n".join(pagina.extract_text() or "" for pagina in reader.pages)
        return texto, len(reader.pages)

    if ext in {"html", "htm"}:
        conteudo = caminho.read_text(encoding="utf-8", errors="ignore")
        try:
            from bs4 import BeautifulSoup
            return BeautifulSoup(conteudo, "html.parser").get_text(separator=" "), 1
        except ImportError:
            return conteudo, 1

    raise ValueError(f"Formato de arquivo não suportado: .{ext}")
