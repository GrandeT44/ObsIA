# REQUISITOS — Agente de Estudos

> Documento de requisitos do produto (PRD) e especificação inicial de desenvolvimento  
> **Versão:** 0.1.0 — proposta inicial  
> **Data:** 01/12/2026  
> **Plataforma-alvo:** Linux (desktop)  
> **Status:** escopo inicial definido; decisões de implementação sujeitas a validação no protótipo

---

## 1. Visão do produto

Desenvolver um **aplicativo desktop para Linux**, independente do editor de notas, que utiliza anotações locais do estudante para organizar o aprendizado, gerar avaliações personalizadas e acompanhar a evolução em relação a objetivos definidos pelo usuário.

O produto não deve ser apenas um chat com acesso às anotações. Seu diferencial é o ciclo **ler → identificar conceitos → avaliar → corrigir → estimar domínio → recomendar o próximo estudo**.

A interface terá identidade própria, **inspirada na organização do Obsidian e na visualização de atividade do GitHub**, sem reproduzir marcas, códigos ou recursos visuais proprietários.

O nome do projeto é **ObsIA**

### 1.1 Princípios

1. **Local-first:** anotações, questões, respostas, configurações e histórico são persistidos no computador do usuário.
2. **IA sob controle:** modelos externos são opcionais/configuráveis; trechos de notas podem ser enviados à API para processamento, com transparência e controles.
3. **Aprendizado mensurável:** a existência de uma nota não equivale a domínio; o desempenho em avaliações fornece evidências de aprendizagem.
4. **Recomendações explicáveis:** sempre indicar por que um tópico foi escolhido, quais erros motivaram a revisão e quais notas o fundamentam.
5. **Evolução incremental:** entregar um fluxo completo e funcional antes de implementar funcionalidades avançadas.
6. **Independência do Obsidian:** a integração inicial lê arquivos `.md`; conectores adicionais poderão ser adicionados no futuro.

## 2. Público, objetivos e limites

**Usuário inicial:** estudante/autodidata que organiza materiais em um vault do Obsidian ou em pastas Markdown no Linux.

**Objetivos do usuário:**
- Cadastrar um ou mais objetivos de estudo (ex.: aprender redes de computadores).
- Autorizar a leitura de uma pasta local com anotações.
- Receber uma **prova diária** com questões inéditas e contextualizadas a partir dos conceitos estudados.
- Responder dentro do próprio aplicativo, visualizar correções e entender os erros.
- Ver quais tópicos exigem revisão e qual o próximo foco recomendado.
- Manter dados de estudo e notas disponíveis localmente, mesmo sem internet.

**Fora do escopo inicial:** sincronização em nuvem, multiusuário, aplicativo mobile, edição de notas pelo agente, publicação de cursos, compartilhamento social, gamificação competitiva, tutoria por voz, exercícios com correção automática de código, RAG vetorial obrigatório e agentes autônomos com permissão para executar comandos no sistema.

## 3. Plataforma e tecnologias propostas

| Camada | Escolha inicial | Observação |
|---|---|---|
| Sistema operacional | **Linux desktop** | Primeira validação em Ubuntu/Pop!_OS; outras distribuições depois |
| Interface | **React + TypeScript + Vite** | Componentes reutilizáveis e navegação local |
| Empacotamento desktop | **Tauri 2** | Janela nativa e empacotamento `.deb` inicialmente |
| Backend local | **Python + FastAPI** | Análise, regras de negócio e integração com IA |
| Persistência | **SQLite** | Arquivo local; migrações versionadas |
| Indexação textual | Leitura incremental de Markdown; SQLite FTS5 opcional | Sem embeddings no primeiro marco |
| Modelos | Provedor configurável via API | Nenhum provedor fixo no domínio da aplicação |
| Validação da IA | JSON Schema + regras determinísticas | Gabaritos precisam de validação adicional |
| Design | Visual híbrido Obsidian + GitHub | Tema escuro primeiro |

### 3.1 Decisão de implantação

**Desenvolvimento:** frontend Tauri e backend Python rodando localmente, com comandos separados para facilitar depuração.

**Distribuição:** testar um **sidecar** do backend empacotado com o Tauri (por exemplo, executável Python gerado no build). O empacotamento deve iniciar e encerrar o backend junto com a aplicação, sem exigir que o usuário rode comandos manuais. A viabilidade, compatibilidade de bibliotecas e tamanho final precisam ser validados em um protótipo Linux antes de assumir esse modelo como definitivo.

**Rede:** o backend, se usar HTTP local, deve escutar apenas em `127.0.0.1`, exigir autenticação local por token efêmero e restringir origens autorizadas. Não expor endpoints na LAN por padrão.

## 4. Escopo por versões

### MVP 0.1 — Fluxo completo de avaliação (prioridade P0)

- Selecionar uma pasta/vault local com `.md`.
- Ler notas em modo somente leitura e registrar sua origem.
- Cadastrar um objetivo de estudo ativo.
- Extrair e relacionar conceitos relevantes às notas e ao objetivo.
- Gerar uma prova com **10 questões de múltipla escolha, uma resposta correta por questão**, fundamentadas nas notas, evitando cópia literal.
- Renderizar a prova no aplicativo, salvar respostas e corrigir.
- Mostrar pontuação, gabarito, justificativas e referências às notas utilizadas.
- Salvar histórico e domínio estimado por conceito em SQLite.
- Dashboard com lista de provas, próximos estudos e um heatmap básico de atividade.
- Manter uma prova diária disponível: gerar **no primeiro início do aplicativo no dia** ou sob solicitação, sem duplicá-la para o mesmo objetivo/data.
- Configurar provedor de IA/API e indicar erros de conectividade sem perder dados locais.

### 0.2 — Revisões inteligentes (P1)

- Mini-quizzes de 2 a 5 perguntas.
- Fila de revisão de erros e conceitos com baixo domínio.
- Agendamento local e notificações opcionais.
- Tipos adicionais de pergunta: verdadeiro/falso e múltiplas respostas.
- Dificuldade progressiva baseada em resultados observados.
- Relatórios de evolução por conceito e por período.

### 0.3+ — Expansões (P2 / backlog)

- Perguntas abertas com avaliação assistida pela IA.
- Algoritmo de revisão espaçada (ex.: FSRS) com dados suficientes de histórico.
- Busca semântica/embeddings e mapa de dependências entre conceitos.
- Plugin próprio do Obsidian, conectores para outras fontes de anotações.
- Novas distribuições Linux, AppImage/Flatpak, portabilidade e exportação avançada.
- Personalização de frequência, duração e tipos de avaliações.

> **Regra de escopo:** novas ideias entram no backlog; não bloqueiam a entrega do MVP 0.1.

## 5. Requisitos funcionais — MVP 0.1

### 5.1 Configuração e fontes

- **RF-001 — Primeiro acesso:** apresentar configuração inicial para selecionar vault, criar objetivo e configurar provedor de IA.
- **RF-002 — Permissões de leitura:** acessar somente pastas autorizadas; nunca varrer automaticamente a pasta pessoal inteira.
- **RF-003 — Leitura de Markdown:** processar `.md` recursivamente, suportar UTF-8, títulos, links internos e YAML frontmatter simples. Ignorar `.obsidian`, `.git`, diretórios ocultos e pastas explicitamente excluídas por padrão.
- **RF-004 — Sincronização incremental:** identificar arquivos novos, alterados, movidos ou removidos usando caminho, `mtime` e hash de conteúdo, com revarredura sob demanda. Arquivos removidos não devem apagar o histórico das provas.
- **RF-005 — Preservação:** não editar, renomear, mover ou excluir notas; permitir abrir a nota de origem no editor padrão/Obsidian.
- **RF-006 — Filtros:** permitir incluir/excluir subpastas e desabilitar uma fonte de notas.

### 5.2 Objetivos e conceitos

- **RF-007 — Objetivo de estudo:** registrar título, descrição e status; permitir um objetivo ativo no MVP.
- **RF-008 — Extração de conceitos:** gerar uma lista revisável de conceitos a partir das notas e do objetivo; evitar duplicatas evidentes.
- **RF-009 — Proveniência:** cada conceito e questão devem guardar referência às notas que os sustentam.
- **RF-010 — Estado inicial:** novos conceitos começam com domínio **desconhecido**, e não com 0% de conhecimento.

### 5.3 Gerador de provas

- **RF-011 — Prova diária:** apresentar uma prova por dia civil local e por objetivo ativo, gerada ao abrir o programa se ainda não existir; suportar geração manual quando a prova do dia estiver ausente.
- **RF-012 — Composição:** 10 questões de resposta única para o MVP; priorizar diversidade de conceitos e contextualização prática. Em dias com poucas notas, reduzir cobertura com aviso honesto, sem inventar conteúdo.
- **RF-013 — Níveis:** classificar questões como introdutória, intermediária ou avançada; no início usar mistura conservadora até haver dados suficientes.
- **RF-014 — Geração estruturada:** IA deve devolver pergunta, 4 alternativas, identificador da resposta correta, explicação, conceito(s), dificuldade e referência(s) de origem em estrutura validável.
- **RF-015 — Não copiar e colar:** reformular ideias em cenários/aplicações próprias; preservar termos técnicos necessários, mas não reproduzir longos trechos das notas.
- **RF-016 — Validação:** rejeitar saída fora do esquema, perguntas sem evidência, opções duplicadas, gabarito ausente, múltiplas alternativas plausivelmente corretas ou justificativa inconsistente; regenerar questões rejeitadas dentro de limite configurado. Uma segunda verificação por IA pode apoiar a revisão, mas não substitui validação e possibilidade de denúncia pelo estudante.
- **RF-017 — Confiabilidade das notas:** não presumir que toda anotação está correta. Quando a fonte parecer contraditória/errada, marcar a questão para revisão em vez de tratá-la como verdade incontestável.
- **RF-018 — Persistência e idempotência:** salvar a prova aprovada no SQLite antes de exibir. Reabrir a mesma prova não gera novas questões nem consome API novamente.
- **RF-019 — Falhas:** se a API estiver indisponível, exibir provas já armazenadas e permitir nova tentativa de geração sem perda de respostas.

### 5.4 Realização e correção

- **RF-020 — Interface de prova:** mostrar enunciado, alternativas A–D, progresso, navegação entre questões e opção de finalizar.
- **RF-021 — Rascunho:** salvar escolha de cada questão imediatamente, permitindo retomar uma prova não finalizada.
- **RF-022 — Finalização:** antes de finalizar, avisar sobre perguntas não respondidas; após confirmação, bloquear edição das respostas.
- **RF-023 — Correção local:** comparar alternativas com o gabarito salvo, sem chamar API por resposta; pontuação inicial = acertos / total de questões × 100.
- **RF-024 — Revisão:** mostrar acerto/erro, gabarito e explicação para cada questão; oferecer link para nota(s) de origem e sinalização de questão incorreta/ambígua.
- **RF-025 — Histórico:** listar provas anteriores por data, objetivo, status e resultado; consultar uma prova concluída integralmente.

### 5.5 Progresso e recomendações

- **RF-026 — Registro de evidências:** associar o resultado de cada questão aos conceitos avaliados.
- **RF-027 — Domínio estimado:** calcular e armazenar indicador inicial por conceito com `score`, `confidence` e número de evidências. É uma **estimativa**, não uma medição exata de conhecimento; ausência de tentativas = desconhecido.
- **RF-028 — Recomendação inicial:** destacar até 3 conceitos para revisar com justificativa baseada nos resultados e nas notas; se não houver evidência, recomendar avaliação diagnóstica.
- **RF-029 — Dashboard:** exibir objetivo ativo, próxima prova, últimas notas avaliadas, revisões recomendadas, histórico resumido e heatmap de atividade diária.
- **RF-030 — Explicabilidade:** sempre distinguir informações extraídas de notas, inferências da IA e resultados observados em prova.

## 6. Requisitos de interface e identidade visual

### 6.1 Direção de design

Tem uma pasta chamada ObsIA-referencia, tome ela apenas como referência mas não para fazer todo o projeto.

**Referência Obsidian:** atmosfera de ferramenta de conhecimento pessoal, tema escuro, navegação lateral compacta, organização em painéis, tipografia legível e acentos roxos.

**Referência GitHub:** organização de projetos e atividades, cards discretos, métricas claras, estados visuais consistentes e **heatmap de contribuições** em células por dia.

**Identidade própria:** não copiar logotipos, nomes visuais ou telas literalmente. O software precisa parecer um aplicativo de estudos, não um clone de editores ou de plataformas de código.

### 6.2 Layout principal

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│ Agente de Estudos                [Objetivo ativo]              [Configurações]│
├───────────────┬────────────────────────────────┬────────────────────────────┤
│ Navegação     │ Conteúdo principal             │ Painel contextual          │
│               │                                │                            │
│ Dashboard     │ Resumo do dia                  │ Próximo foco              │
│ Prova de hoje │ Prova / relatório              │ Conceitos relacionados    │
│ Histórico     │ Heatmap + progresso            │ Fontes e justificativas   │
│ Conhecimento  │                                │                            │
│ Notas         │                                │                            │
└───────────────┴────────────────────────────────┴────────────────────────────┘
```

### 6.3 Requisitos visuais e de usabilidade

- **UI-001:** tema escuro como padrão, com tons grafite, divisórias sutis e destaque roxo; verde para atividade/progresso, sem depender exclusivamente de cor.
- **UI-002:** sidebar recolhível, indicação da página ativa, títulos claros e navegação por teclado.
- **UI-003:** telas previstas: **Configuração inicial**, **Dashboard**, **Prova**, **Resultado**, **Histórico**, **Conhecimento**, **Notas/Fonte** e **Configurações**.
- **UI-004:** prova em área central sem elementos que distraiam; progresso sempre visível; feedback apenas após finalizar a prova no modo avaliação.
- **UI-005:** heatmap no estilo calendário de contribuições, com tooltip contendo data, número de questões respondidas e provas concluídas; sem atribuir acertos a dias sem prova.
- **UI-006:** componentes com estados de carregando, vazio, erro e sucesso; nada de botões decorativos sem função.
- **UI-007:** layout utilizável em resolução de **1366×768**, com barras laterais adaptáveis; permitir redimensionar janela.
- **UI-008:** contraste e foco visível, labels e navegação por teclado; não depender de animações intensas.
- **UI-009:** português brasileiro no MVP; código preparado para internacionalização posterior.

## 7. Modelo de dados SQLite — versão inicial

Banco: arquivo SQLite local com migrações. **Fonte da verdade das notas continua sendo o arquivo Markdown**; o banco mantém metadados, histórico, questões e estimativas.

| Tabela | Finalidade | Campos principais |
|---|---|---|
| `sources` | Vaults/pastas autorizadas | `id`, `name`, `root_path`, `enabled` |
| `notes` | Índice de notas | `id`, `source_id`, `relative_path`, `title`, `content_hash`, `indexed_at`, `missing_at` |
| `goals` | Objetivos do estudante | `id`, `title`, `description`, `status` |
| `concepts` | Conceitos associados a objetivo | `id`, `goal_id`, `name`, `description` |
| `note_concepts` | Associação N:N | `note_id`, `concept_id` |
| `assessments` | Provas geradas | `id`, `goal_id`, `kind`, `for_date`, `status`, `generation_key`, `created_at`, `finished_at` |
| `questions` | Questões e gabaritos | `id`, `type`, `stem`, `difficulty`, `explanation`, `validation_status` |
| `question_options` | Alternativas | `id`, `question_id`, `option_key`, `body`, `is_correct`, `position` |
| `question_concepts` | Conceitos avaliados | `question_id`, `concept_id` |
| `question_sources` | Evidência de origem | `question_id`, `note_id`, `source_locator`, `excerpt_hash` |
| `assessment_items` | Ordem das questões na prova | `id`, `assessment_id`, `question_id`, `position` |
| `answers` | Respostas e correção | `id`, `assessment_item_id`, `answer_json`, `is_correct`, `graded_at` |
| `concept_mastery` | Estimativa por conceito | `concept_id`, `score`, `confidence`, `evidence_count`, `updated_at` |
| `activity_events` | Heatmap/histórico de atividade | `id`, `event_type`, `event_at`, `assessment_id` |
| `app_settings` | Preferências locais | `key`, `value_json` |

**Relacionamentos:** `sources 1:N notes`; `goals 1:N concepts/assessments`; `notes N:N concepts`; `assessments 1:N assessment_items`; `questions 1:N options`; `questions N:N notes/concepts`; `assessment_items 1:0..1 answers`; `concepts 1:0..1 concept_mastery`.

**Regras de integridade:** chaves estrangeiras habilitadas, `UNIQUE(source_id, relative_path)` para notas, posições únicas em cada prova, quatro alternativas A–D para questões do MVP e apenas uma correta, verificada na camada de serviço. Um identificador `generation_key` único evita criar a mesma prova diária duas vezes. Para questões futuras de múltiplas respostas, a estrutura das alternativas já admite mais de uma correta.

**Regras de retenção:** provas concluídas e respostas permanecem consultáveis mesmo que uma nota seja alterada/removida; referências obsoletas devem ser sinalizadas. Não armazenar cópias completas das notas no banco por padrão. Segredos da API não devem ir para SQLite.

> Implementação SQL de referência: `schema.sql` (arquivo acompanhante, com tabelas, índices e restrições principais).

## 8. Contrato inicial para a IA

O backend deverá enviar ao modelo apenas um conjunto delimitado de trechos permitidos, objetivo de estudo, conceitos relevantes, dificuldade e especificação da saída.

Exemplo **ilustrativo** de estrutura por questão:

```json
{
  "type": "single_select",
  "stem": "Um notebook não recebe resposta do servidor DHCP. O que pode ocorrer?",
  "difficulty": "intermediate",
  "concepts": ["DHCP", "APIPA"],
  "options": [
    { "key": "A", "text": "..." },
    { "key": "B", "text": "..." },
    { "key": "C", "text": "..." },
    { "key": "D", "text": "..." }
  ],
  "correct_key": "B",
  "explanation": "...",
  "source_note_ids": [17]
}
```

**Regras de validação antes de salvar:**

1. Resposta compatível com JSON Schema, com todos os campos obrigatórios e tipos esperados.
2. A–D presentes, quatro textos não vazios e distintos, chave do gabarito existente.
3. Conceitos e IDs de notas existem e foram enviados/recuperados do conjunto permitido.
4. Pergunta fundamentada no material, sem depender de informação inventada sobre o usuário.
5. Checagem de ambiguidade, coerência do gabarito e explicação; rejeitar/registrar para correção se houver dúvida.
6. Evitar repetição de perguntas ou cenários praticamente idênticos no mesmo conjunto e em provas recentes.
7. Registrar versão do gerador e modelo utilizado, **sem guardar a chave da API ou a íntegra das notas nos logs**.

**Nota:** JSON válido não é sinônimo de pergunta verdadeira. A geração por IA deve ter uma etapa de validação e mecanismo de denúncia de erro.

## 9. Privacidade, segurança e operação offline

- **SEG-001:** persistência local de notas, banco, respostas e histórico.
- **SEG-002:** informar, antes do primeiro uso de API externa, que **trechos das notas serão transmitidos para processamento**. Permanecer localmente armazenado não significa não ser enviado.
- **SEG-003:** seleção explícita de fontes e possibilidade de excluir arquivos/pastas do processamento externo; não enviar arquivos inteiros quando um trecho basta.
- **SEG-004:** segredos em cofre de credenciais do sistema (Secret Service/libsecret, quando disponível) ou mecanismo seguro equivalente; nunca em código, commits ou logs.
- **SEG-005:** não aceitar comandos de execução de sistema vindos de notas ou respostas da IA; tratar conteúdo de notas como dados não confiáveis.
- **SEG-006:** criptografia em trânsito HTTPS para API; backend local limitado ao loopback e protegido contra acesso indevido de outros processos/sites.
- **SEG-007:** aplicativo utilizável offline para consultar notas indexadas, provas já geradas, correções e histórico. **Nova geração por API externa requer internet**.
- **SEG-008:** permitir backup/exportação do banco local e documentar recuperação; cópias nunca devem modificar os arquivos originais do vault.
- **SEG-009:** exibir de modo compreensível as políticas de retenção do provedor selecionado; não prometer retenção zero universalmente.

## 10. Requisitos não funcionais

- **RNF-001 — Inicialização:** inicializar interface e acessar histórico local sem depender de conexão externa.
- **RNF-002 — Resiliência:** quedas do backend, API indisponível e fechamento inesperado não devem corromper o banco nem perder respostas confirmadas.
- **RNF-003 — Integridade:** migrações versionadas, transações SQLite, modo WAL quando apropriado e rotina de backup com cópia consistente.
- **RNF-004 — Observabilidade:** logs locais com níveis de severidade, sem registrar textos integrais das notas, respostas sensíveis ou credenciais.
- **RNF-005 — Evolução:** separar conectores, regras de domínio, provedores de IA, persistência e interface; testes automatizados nas regras centrais.
- **RNF-006 — Compatibilidade:** validar primeiro em uma distribuição Linux escolhida para desenvolvimento (sugestão Ubuntu/Pop!_OS), depois ampliar suporte.
- **RNF-007 — Acessibilidade:** utilização por teclado, contraste adequado e foco claramente visível.
- **RNF-008 — Performance:** indexação incremental, interface responsiva em um vault de referência com pelo menos 1.000 notas Markdown pequenas; definir métricas de tempo após primeiro benchmark real.

## 11. Fluxos principais

### 11.1 Configuração inicial

1. Usuário escolhe uma pasta/vault e aprova as exclusões.
2. App lê nomes, hashes e conteúdo permitido sem alterar arquivos.
3. Usuário registra o objetivo de estudo.
4. Configura provedor de IA e concede consentimento de processamento externo.
5. Sistema indexa notas e gera uma primeira prova diagnóstica conforme disponibilidade de conteúdo.

### 11.2 Prova diária

1. Ao iniciar, verificar data local e prova diária do objetivo ativo.
2. Se não houver prova, selecionar conceitos/trechos e solicitar geração.
3. Validar a saída; salvar prova e questões em uma transação.
4. Exibir prova, persistir seleções e permitir retomada.
5. Finalizar, corrigir localmente e registrar eventos.
6. Atualizar evidências de domínio e sugerir até três próximos focos.

### 11.3 Alteração de nota

1. Detectar mudança no hash ou caminho.
2. Atualizar índice e associações conforme necessário.
3. Manter questões históricas imutáveis, com aviso de fonte alterada quando aplicável.
4. Considerar conteúdo atualizado nas próximas provas.

## 12. Estrutura proposta do repositório

```text
study-agent/
├── REQUISITOS.md
├── README.md
├── CHANGELOG.md
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── features/
│   │   └── styles/
│   └── package.json
├── src-tauri/
│   └── ...
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── connectors/
│   │   │   └── markdown.py
│   │   ├── domain/
│   │   ├── services/
│   │   │   ├── generation.py
│   │   │   ├── validation.py
│   │   │   ├── grading.py
│   │   │   └── mastery.py
│   │   ├── providers/
│   │   └── storage/
│   ├── migrations/
│   └── tests/
├── docs/
└── scripts/
```

**Diretórios de dados em Linux:** usar os caminhos XDG apropriados para dados, configurações, cache e logs (não criar banco dentro do repositório em produção). Exemplo de destino de dados: `~/.local/share/study-agent/`, respeitando `XDG_DATA_HOME` quando definido. Não assumir caminhos fixos para o Obsidian.

## 13. Critérios de aceite do MVP

- **CA-001:** selecionar vault com pelo menos 20 notas `.md` e indexá-lo sem modificar os arquivos (comparação de hashes antes/depois).
- **CA-002:** cadastrar objetivo e obter uma prova de 10 perguntas válidas, com quatro alternativas e gabarito único por pergunta.
- **CA-003:** cada questão indica pelo menos um conceito e uma fonte rastreável; questões ambíguas podem ser sinalizadas.
- **CA-004:** responder parcialmente, fechar e reabrir o programa preserva todas as seleções.
- **CA-005:** finalizar corrige exatamente o gabarito persistido, mostra explicações e grava as evidências de cada conceito.
- **CA-006:** reabrir o programa no mesmo dia apresenta a mesma prova diária, sem novas chamadas ao modelo.
- **CA-007:** sem internet, provas geradas, resultados e histórico funcionam; tentar gerar nova prova exibe falha recuperável.
- **CA-008:** arquivo Markdown alterado é reindexado; o registro de uma prova antiga não se perde.
- **CA-009:** aplicação roda em Linux com interface Tauri e apresenta visual escuro inspirado em Obsidian + GitHub, com navegação e heatmap básicos.
- **CA-010:** chave da API não aparece no banco, logs, repositório ou interface após cadastrada.
- **CA-011:** erros de geração não resultam em provas incompletas exibidas como finalizadas.
- **CA-012:** em um objetivo sem tentativas anteriores, domínio aparece como **desconhecido**, sem porcentagem inventada.

## 14. Ordem recomendada de implementação

1. **Fundação:** repositório, estrutura Tauri/React e backend Python; conexão local segura; SQLite/migrações.
2. **Leitor:** selecionar pasta e indexar `.md` em modo somente leitura.
3. **Domínio:** objetivos, conceitos, proveniência e seleção de trechos.
4. **IA:** contrato estruturado, gerador, verificação e persistência de perguntas.
5. **Prova:** UI, respostas em rascunho, finalização e correção local.
6. **Evolução:** domínio estimado, justificativas, histórico e heatmap.
7. **Experiência Linux:** integração, recuperação de erros, empacotamento `.deb`, testes de aceite.
8. **Versões posteriores:** quizzes rápidos, notificações e revisão espaçada.

## 15. Decisões em aberto (não bloqueantes)

- Nome definitivo e identidade visual própria do aplicativo.
- Distribuição Linux de referência e arquitetura alvo (ex.: x86-64).
- Provedor de IA prioritário, limite de custo por prova e modelo inicial.
- Fórmula de domínio inicial: propor heurística transparente e depois validar com resultados reais, evitando apresentar confiança excessiva.
- Tratamento de arquivos anexos (`.pdf`, imagens), links e notas muito longas — fora do primeiro escopo.
- Mecanismo de agendamento da prova com app fechado — pós-MVP; no MVP gera ao abrir.

---

## 16. Referências técnicas

- Tauri 2 — pré-requisitos Linux: https://v2.tauri.app/start/prerequisites/
- Tauri 2 — empacotamento de executáveis auxiliares: https://v2.tauri.app/develop/sidecar/
- Tauri 2 — distribuição Debian: https://v2.tauri.app/distribute/debian/
- SQLite FTS5: https://www.sqlite.org/fts5.html

**Regra final do projeto:** priorizar uma aplicação Linux que lê notas locais, gera provas úteis, corrige de modo confiável e registra aprendizado. Automação e inteligência avançada serão adicionadas após a validação desse ciclo fundamental.
