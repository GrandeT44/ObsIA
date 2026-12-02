# Validação do MVP 0.1

Registro de implementação e verificações em 01/12/2026, Pop!_OS 22.04 x86-64. As provas de teste usam material sintético e um adaptador simulado; nenhum vault real foi autorizado nem enviado a serviços externos durante o desenvolvimento.

## Evidências

- Suíte de domínio/API: 11 testes. Abrange leitura somente leitura de 20 notas, exclusões, links simbólicos, detecção de movimento, prova de 10 questões, persistência de rascunho após nova conexão, bloqueio após finalização, correção local, idempotência, concorrência, rollback de provas inválidas, rejeição por revisão, proveniência inválida, autenticação, CORS, sigilo de chave na API/SQLite, denúncia, fonte alterada, fonte removida, operação sem API e backup.
- Navegador Chrome headless: fluxo com 10 escolhas e correção 100%, navegação para retomar a prova, denúncia, conceitos e fontes; zero erros JavaScript. Layout verificado em 1366×768 e 800×768, sem overflow horizontal da página.
- TypeScript e build Vite: compilação de produção bem-sucedida. React 19, Vite 6 e Node 22 isolado em `/tmp` durante a validação; o Node 12 do sistema não foi substituído.
- Ruff: análise estática sem erros e código Python formatado.
- PyInstaller: executável de aproximadamente 18 MB. Teste isolado confirmou inicialização, migrações embutidas, API autenticada, criação de banco vazio e encerramento pelo fechamento do pipe do processo pai.
- Benchmark sintético de 1.000 notas Markdown de aproximadamente 1 KB: primeira indexação **0,1065 s**, revarredura **0,0890 s**, hashes preservados. Uma medição neste computador, com arquivos pequenos em cache; não é SLA nem prova de desempenho em discos lentos ou vaults extensos. A revarredura relê os arquivos para detectar mudanças por hash, mas evita regravar entradas inalteradas. Extração de conceitos e IA não estão incluídas no tempo.

## Critérios de aceite

| Critério | Situação |
|---|---|
| CA-001 — 20 notas sem alteração | Testado com hashes antes/depois em vault sintético. |
| CA-002 — dez questões, quatro alternativas e um gabarito | Contrato/serviço testados com provedor simulado; integração real pendente. |
| CA-003 — conceitos, fontes e denúncia | Testado em serviço, API e interface. |
| CA-004 — rascunhos persistentes | Testado com reabertura da conexão SQLite e retomada na interface. |
| CA-005 — correção e evidências | Testado, inclusive finalização idempotente e respostas ausentes. |
| CA-006 — mesma prova diária | Testado com contagem das chamadas ao provedor e solicitações concorrentes no processo. |
| CA-007 — consulta offline e erro recuperável | Testado com adaptador indisponível e prova existente; nenhum dado local é apagado. |
| CA-008 — reindexação preserva histórico | Testado com alteração e remoção de fonte. |
| CA-009 — aplicativo Tauri Linux | Código e configuração presentes; **não homologado**. Faltam Rust/Cargo, WebKitGTK 4.1 e librsvg no ambiente. |
| CA-010 — chave fora do SQLite/logs/interface | API não devolve chave e teste verifica ausência no dump SQLite; adapter Secret Service presente. Cofre real ainda não homologado. |
| CA-011 — falha sem prova parcial | Testado: validação/revisão falham antes da transação de gravação. |
| CA-012 — domínio inicial desconhecido | Testado na API; interface exibe “Desconhecido”. |

## Decisões e limites

**Conceitos.** O MVP extrai candidatos dos títulos/subtítulos de Markdown e associa sua origem. Não interpreta YAML complexo. O estudante decide a relevância; a IA recebe o objetivo e os conceitos habilitados. Não há embeddings nem extração semântica validada. Notas maiores que 2 MB são ignoradas com aviso; no processamento externo, usa-se no máximo o início de 16 notas, 2.500 caracteres por nota. Notas longas podem exigir divisão manual para ampliar cobertura.

**Qualidade da IA.** Pydantic valida estrutura estrita, quatro alternativas distintas, chave única, conceitos/fontes permitidos e evidências literais presentes nos trechos. Há rejeição de enunciados muito semelhantes e cópia extensa, seguida por revisão do próprio provedor. A revisão adicional não é uma prova formal de correção, não garante detectar todo erro das notas e pode compartilhar vieses do gerador. Questões rejeitadas não são salvas; denúncias de questões publicadas são persistidas, marcam a questão e removem sua contribuição da estimativa. O resultado histórico permanece imutável. É necessária avaliação pedagógica com notas reais antes de considerar RF-016/RF-017 plenamente homologados.

**Geração diária.** A chave combina objetivo e data civil local. Um lock serializa geração dentro do processo e uma restrição UNIQUE protege a base. Use uma instância desktop por diretório de dados: ainda não há coordenação distribuída de chamadas de API entre dois processos independentes. Após uma falha, o usuário pode tentar novamente. Até três tentativas; cada tentativa válida estruturalmente pode usar uma segunda chamada para revisão. Não há garantia de custo monetário fixo entre provedores.

**Domínio.** Score é a média de acertos observados por conceito. Confiança é `n / (n + 10)`; não é uma probabilidade calibrada. Ausência de evidências produz `null`, exibido como desconhecido. Questões denunciadas são excluídas. Recomendações usam menor score, depois menor confiança, até três conceitos, com erros recentes e referências quando disponíveis. O heatmap contabiliza escolhas não vazias e provas na data local da finalização; rascunhos não contam como estudo concluído.

**Privacidade e cofre.** O frontend não guarda token/chave em localStorage. A chave é limpa do formulário ao enviar, não retorna na API e só é passada ao adaptador Secret Service. Falhas no cofre não causam fallback inseguro. O consentimento informa limites do material enviado e o usuário cadastra a política do provedor; retenção zero não é prometida. Sem credenciais reais, o caminho de rede HTTPS e o cofre ainda precisam de teste integrado. O token aparece no terminal exclusivamente no launcher de desenvolvimento; no desktop, passa pelo pipe privado.

**Native Linux.** Tauri, janela redimensionável, seletor de pasta, CSP e ciclo de vida estão implementados, mas não compilados neste host. O executável Python está validado separadamente. Não existe `.deb` homologado nem garantia de compatibilidade entre distribuições nesta entrega. O Node 22 usado para validar está isolado em `/tmp`, não configura permanentemente o ambiente do usuário. Consulte os pré-requisitos e scripts no README.

**Pós-MVP.** Notificações, FSRS, quizzes curtos, múltiplas respostas, perguntas abertas, busca semântica, exportação avançada e edição de notas permanecem fora do escopo. Não foram adicionadas funções simuladas para aparentar que esses recursos existem.
