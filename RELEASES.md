# Atualizações do DIPJE pelo GitHub Releases

O inicializador `DIPJE-Launcher.exe` é instalado uma vez. Em cada abertura, ele consulta a última Release estável de `raphaeldarco/API_LAUCHER`, baixa `DIPJE-Windows.zip` quando a versão local está desatualizada e inicia `app/API_Dipje.exe`.

O `config.ini` e os relatórios ficam na mesma pasta do inicializador. O pacote da aplicação não deve incluir nem substituir `config.ini`. A aplicação usa `DIPJE_DATA_DIR`, variável definida pelo inicializador, para localizar esses dados.

## Preparar uma versão

Com as dependências do projeto e PyInstaller instalados no ambiente de desenvolvimento:

```powershell
pyinstaller --noconfirm --clean --onefile --windowed --name API_Dipje API_Dipje.py
pyinstaller --noconfirm --clean --onefile --windowed --name DIPJE-Launcher launcher.py
Compress-Archive -Path dist\API_Dipje.exe -DestinationPath dist\DIPJE-Windows.zip -Force
```

Crie uma GitHub Release estável com uma tag de versão, como `v1.4.1`. Anexe estes dois arquivos:

- `DIPJE-Windows.zip` — obrigatório para o atualizador; deve conter `API_Dipje.exe` na raiz do ZIP.
- `DIPJE-Launcher.exe` — necessário apenas na instalação inicial ou quando o próprio inicializador mudar.

Não marque a Release como pré-lançamento ou rascunho. O repositório precisa ser público para o download sem token. Se mudar o proprietário ou o nome do repositório, atualize `OWNER` e `REPOSITORY` em `launcher.py` e publique um novo inicializador.

## Instalação do usuário

O usuário coloca `DIPJE-Launcher.exe` na pasta de trabalho do DIPJE e o executa. Na primeira execução, o inicializador cria a pasta `app`, instala a versão mais recente e mantém/cria `config.ini` na pasta de trabalho. Nas execuções seguintes, compara a tag instalada com a última Release.

O inicializador não requer bibliotecas Python no computador do usuário. O ZIP baixado contém o executável PyInstaller da aplicação. No primeiro uso, ou quando houver versão nova, é necessário acesso à internet e ao GitHub. Se o acesso falhar e já houver uma versão instalada, o inicializador abre essa versão.

## Publicação segura

Publique apenas artefatos produzidos por você e revise o conteúdo do pacote antes de anexá-lo. O atualizador verifica o SHA-256 quando a API do GitHub fornece o digest do asset. Releases de repositório público devem conter somente arquivos destinados aos usuários; nunca inclua `config.ini`, credenciais ou dados reais.
