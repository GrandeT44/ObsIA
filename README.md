# ObsIA

Aplicativo de estudos local para Linux: lê uma pasta Markdown autorizada, propõe uma prova diária de 10 questões, salva respostas e registra evidências de aprendizado. Implementação inicial do MVP descrito em [REQUISITOS.md](REQUISITOS.md). A pasta `ObsIA-referencia` foi preservada e usada somente como referência de direção visual.

## Estado da implementação

O fluxo React + FastAPI + SQLite funciona e foi testado com um provedor simulado. O backend foi empacotado e executado com PyInstaller. **A janela Tauri e o instalador `.deb` ainda não foram compilados/validados neste ambiente**, que não tem Rust/Cargo nem WebKitGTK 4.1. Também falta validação com credenciais de um provedor real e com o cofre Secret Service de uma sessão desktop. Não considere estes pontos aceitos apenas porque o código está presente.

Implementados: configuração de fontes e objetivo; indexação somente leitura; conceitos revisáveis; geração/revisão estruturada; prova diária persistente; respostas em rascunho; correção local; histórico; estimativa de domínio; recomendações; denúncias; heatmap; backup; shell Tauri e scripts de distribuição. Consulte [docs/VALIDACAO.md](docs/VALIDACAO.md) para limites e evidências.

## Desenvolvimento

Pré-requisitos: Python 3.10+, venv e Node.js **22.12+** com npm. Node 12 não é compatível com o frontend.

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
```

`frontend/package-lock.json` fixa as dependências JavaScript. `backend/requirements-lock.txt` registra o ambiente completo de validação, incluindo ferramentas de teste; pode ser instalado em vez do arquivo de desenvolvimento para reproduzir as versões usadas.

Inicie o backend:

```bash
.venv/bin/python backend/run.py
```

Ele escuta exclusivamente em `127.0.0.1`, em uma porta livre, e imprime uma linha JSON com `url` e `token`. **O token autentica esta sessão local:** não o compartilhe ou grave em arquivos de configuração. O launcher desktop recebe a mesma linha por um pipe privado, sem exibi-la na interface.

Em outro terminal:

```bash
npm --prefix frontend run dev
```

Abra `http://127.0.0.1:1420` e informe URL/token do terminal. Este formulário existe somente no modo navegador de desenvolvimento. A conexão é mantida em memória; após recarregar a página, reconecte. Provas e respostas confirmadas continuam no banco.

No primeiro acesso:

1. Em **Configurações**, crie um objetivo e autorize uma pasta específica de notas. No desktop, há um seletor nativo; no navegador, informe o caminho absoluto.
2. Configure inclusões/exclusões relativas à pasta, uma por linha. Diretórios ocultos e links simbólicos são ignorados. Arquivos acima de 2 MB são ignorados com aviso.
3. Revise os conceitos em **Conhecimento**. São candidatos extraídos dos títulos/subtítulos, não conceitos semanticamente confirmados. Desmarque os que não pertencem ao objetivo.
4. Informe URL base HTTPS, modelo e chave de um provedor compatível com Chat Completions e `response_format: json_object`. A chave é guardada exclusivamente no Secret Service do Linux. Se o cofre estiver indisponível, o app recusa salvar a chave; não há fallback em texto simples.
5. Leia a política de retenção do provedor e autorize o envio de trechos. A geração diária será tentada na inicialização da interface ou poderá ser solicitada pelo botão.

A prova é salva apenas após todas as verificações. Em uma falha, nenhum conjunto parcial é apresentado. Reabrir uma prova existente não chama a API novamente. Sem internet, notas locais, provas e histórico continuam disponíveis.

## Desktop Linux e `.deb`

No Ubuntu/Pop!_OS, instale os [pré-requisitos oficiais do Tauri 2](https://v2.tauri.app/start/prerequisites/) e a toolchain Rust estável. Verifique a disponibilidade dos pacotes para sua versão de distribuição:

```bash
sudo apt install libwebkit2gtk-4.1-dev build-essential curl wget file \
  libxdo-dev libssl-dev librsvg2-dev libayatana-appindicator3-dev \
  patchelf xdg-utils gnome-keyring
```

Após configurar Rust/Cargo no PATH:

```bash
./scripts/dev-desktop.sh
```

O script inicia Vite e a janela Tauri; o launcher Rust inicia o Python do `.venv`. O primeiro uso prepara o sidecar exigido pela configuração de empacotamento. Para depurar backend e frontend separadamente, use os comandos da seção anterior.

```bash
./scripts/build-desktop.sh
```

Esse script compila o backend com PyInstaller, coloca o executável com o sufixo do target Rust em `src-tauri/binaries/` e executa `tauri build`. O `.deb` deve ser produzido em `src-tauri/target/release/bundle/deb/`. A distribuição segue o mecanismo de [executáveis auxiliares do Tauri](https://v2.tauri.app/develop/sidecar/); seu build final ainda precisa ser validado no Linux alvo. Construa na distribuição mais antiga que pretende suportar, pois bibliotecas nativas/glibc limitam a portabilidade.

A versão instalada inicia o executável `obsia-backend` ao lado do binário principal. Um pipe monitora o processo pai e solicita encerramento quando a janela/processo termina. A API usa token efêmero, origens autorizadas e porta dinâmica. Nenhum comando vindo de notas ou IA é executado.

## Verificação

```bash
.venv/bin/pytest -q
.venv/bin/ruff check backend scripts
npm --prefix frontend run build
```

Ruff e Playwright são ferramentas opcionais:

```bash
.venv/bin/pip install ruff playwright
PYTHONPATH=backend .venv/bin/python backend/tests/browser_smoke.py
.venv/bin/python scripts/benchmark-index.py
```

O teste de navegador usa o Chrome em `/opt/google/chrome/chrome`, uma porta Vite livre em 1420, dados temporários e um provedor simulado; ajuste o caminho no script se sua instalação for diferente. Ele não configura nem envia notas reais a APIs. O teste de backend também usa exclusivamente arquivos temporários.

Para verificar somente o executável Python:

```bash
./scripts/build-sidecar.sh
.venv/bin/python scripts/check-sidecar.py
```

## Dados, backup e recuperação

- Banco: `${XDG_DATA_HOME:-~/.local/share}/obsia/obsia.sqlite3`.
- Logs: `${XDG_STATE_HOME:-~/.local/state}/obsia/app.log`, com rotação e sem registrar corpos de notas, respostas ou credenciais.
- Segredos: Secret Service do Linux; não ficam no SQLite.
- `OBSIA_DATA_DIR` permite escolher outro diretório de dados para testes. `OBSIA_PORT` pode fixar uma porta local; o padrão é uma porta livre.
- A fonte da verdade das notas é o Markdown original. O banco guarda metadados e hashes, não cópias completas das notas. A consulta offline requer que o arquivo original ainda exista.

**Configurações → Exportar banco SQLite** usa a API de backup consistente do SQLite. Uma cópia com nome único é criada na pasta de dados e também oferecida para download. Respostas e histórico podem conter informações pessoais; proteja suas cópias. Faça backup do vault separadamente.

Para recuperar: encerre o ObsIA e confirme que nenhum backend continua rodando; guarde a pasta de dados atual inteira em outro local; crie uma nova pasta de dados e coloque o backup nela com o nome `obsia.sqlite3`. Não misture arquivos `-wal`/`-shm` de uma base anterior com a base restaurada. Inicie a mesma versão ou uma posterior do app; migrações pendentes serão aplicadas. Os caminhos das fontes devem existir no computador restaurado. O backup não recupera a chave da API; cadastre-a novamente no cofre se necessário.

## Organização

- `frontend/src`: interface React/TypeScript e cliente HTTP local.
- `backend/app/connectors`: acesso somente leitura ao Markdown.
- `backend/app/providers`: adaptador HTTPS configurável e acesso ao cofre.
- `backend/app/services`: geração, validação, correção e estimativa.
- `backend/app/storage` e `backend/migrations`: transações e migrações SQLite.
- `backend/tests`: testes de domínio, API e navegador.
- `src-tauri`: janela, seleção de pasta e ciclo de vida do backend.
- `scripts`: desenvolvimento, empacotamento e verificações isoladas.

A camada de geração aceita um adaptador independente. O primeiro adaptador implementa o protocolo Chat Completions; outros protocolos podem ser adicionados sem mudar correção e persistência. Não há provedor padrão nem dados fictícios na aplicação de produção.
