# ObsIA — REQUISITOS

> **Documento de requisitos do produto (PRD) e planejamento de evolução**  
> **Versão:** 0.2.0 — revisão do direcionamento pedagógico  
> **Data:** 02/12/2026  
> **Plataforma-alvo:** Linux desktop (primeira validação em Pop!_OS/Ubuntu)  
> **Situação:** especificação proposta para a próxima evolução; **não significa que as funcionalidades novas já estejam implementadas**  
> **Documento anterior:** `REQUISITOS-v0.1.0.md`  
> **Base técnica existente:** consultar `README.md` e `docs/VALIDACAO.md` do repositório antes de alterar código.

---

## 1. Visão do produto e mudança de direcionamento

O **ObsIA** é um aplicativo desktop **local-first** que usa anotações Markdown autorizadas, objetivos de estudo e evidências de desempenho para **orientar, exercitar e acompanhar a aprendizagem do estudante**.

**Definição do produto:** um **agente de aprendizagem orientado a objetivos**, e **não** um aplicativo centrado em provas.

O ciclo principal deve ser:

**Definir objetivo → reconhecer o conteúdo disponível → organizar blocos de conhecimento → recomendar atividades → praticar e revisar → registrar evidências → atualizar o direcionamento.**

O estudante deve poder abrir o ObsIA e encontrar uma próxima ação útil, de preferência já preparada: revisão curta, mini-quiz, exercício aplicado, sugestão de estudo ou retomada de uma atividade. **Provas formais serão ocasionais**, iniciadas pelo usuário ou recomendadas em momentos pertinentes, não obrigatórias diariamente.

### 1.1 Princípios inegociáveis

1. **Aprender, não apenas avaliar:** as provas são uma ferramenta entre várias; a experiência principal é a orientação e a prática contínuas.
2. **Local-first:** notas e dados do usuário permanecem em armazenamento local. O envio eventual de **trechos** para uma API depende de autorização informada.
3. **IA seletiva:** o sistema executa localmente tudo que puder; usa modelos generativos quando houver necessidade real de interpretação ou criação.
4. **Transparência financeira:** o usuário vê a estimativa de custo antes de operações relevantes e o gasto aproximado depois de cada chamada, com um orçamento configurável.
5. **Aprendizagem baseada em evidências:** a existência ou extensão de uma nota **não demonstra domínio**. Separar cobertura do conteúdo, prática realizada e domínio estimado.
6. **Explicabilidade:** recomendações indicam o motivo, o objetivo associado, as evidências usadas e as notas de referência quando cabível.
7. **Controle do estudante:** objetivos, fontes, notificações, frequência de avaliações, modelo e orçamento são configuráveis; não executar análises profundas pagas sem consentimento.
8. **Evolução incremental:** preservar funcionalidades existentes e suas bases SQLite por meio de migrações aditivas e testes.
9. **Qualidade pedagógica antes de economia extrema:** não aprovar perguntas ambíguas ou não fundamentadas apenas para reduzir gasto.
10. **Documente função da IA e do programa:** Documente em um arquivo .md as funções que a IA vai ter sobre o programa e o custo de tokens dela, apenas para análise técnica, não é para ficar atualizando toda hora, apenas quando uma nova função for adicionada, assim como função do próprio aplicativo.

### 1.2 O que muda em relação à versão 0.1.0

A versão 0.2.0 redefine algumas funcionalidades e prioridades do ObsIA, mantendo a compatibilidade com o que já foi desenvolvido.

1. Provas e avaliações

As provas deixam de ser obrigatórias e geradas diariamente. Passam a ser realizadas sob demanda ou periodicamente, conforme a necessidade do estudante e as recomendações do agente.

2. Dashboard e direcionamento de estudos

O Dashboard deixa de priorizar a prova do dia e passa a apresentar o próximo foco de estudo, revisões pendentes, atividades recomendadas e evolução do conhecimento.

3. Acompanhamento do aprendizado

O progresso do estudante passa a considerar diferentes evidências de aprendizagem, incluindo mini-quizzes, exercícios práticos, revisões e avaliações. Os resultados das provas deixam de ser o principal indicador de domínio.

4. Gerenciamento das chamadas de IA

Será implementado um gerenciador central responsável por controlar as solicitações aos modelos de inteligência artificial. Esse componente deverá selecionar apenas os conteúdos necessários, reutilizar informações já processadas, evitar chamadas duplicadas, estabelecer limites de consumo e registrar os custos de utilização.

5. Organização do conhecimento

Os conceitos inicialmente identificados pelos títulos e subtítulos das anotações evoluirão para blocos de conhecimento revisáveis. Cada bloco poderá estar vinculado a anotações, objetivos, atividades e outros conhecimentos relacionados, incluindo dependências entre assuntos quando necessário.

6. Configuração inicial do aplicativo

Será implementado um assistente de primeiro acesso (onboarding), responsável por orientar o estudante na configuração inicial do ObsIA. Nele, o usuário poderá definir seus objetivos, selecionar fontes de estudo, configurar o provedor de IA e estabelecer preferências. Essas configurações continuarão disponíveis para edição posteriormente.

7. Configuração dos provedores de IA

O ObsIA passará a oferecer provedores conhecidos pré-configurados, simplificando a integração com modelos de inteligência artificial. Endereços de API e links oficiais das políticas de retenção serão preenchidos automaticamente a partir de um catálogo verificável, reduzindo a necessidade de configurações manuais. Também será mantida a possibilidade de configurar provedores personalizados.

**Regra de compatibilidade:** manter provas, respostas, gabaritos, histórico, fontes e domínio registrados no banco anterior; não apagar nem migrar destrutivamente dados para tornar a nova visão possível.

---

## 2. Estado conhecido da implementação atual

Com base no `README.md` compartilhado pelo desenvolvedor, o MVP já possui React, FastAPI, SQLite, leitura somente leitura de Markdown, conceitos, gerador/revisor de questões, prova persistente, rascunho, correção local, histórico, estimativa de domínio, recomendações, heatmap e backup. Existem scripts para Tauri 2 e empacotamento do backend com PyInstaller.

Foram relatados testes de backend e frontend aprovados e a abertura da janela Tauri em modo de desenvolvimento no Pop!_OS. Isso **não comprova** que o pacote `.deb`, o uso com credenciais reais ou todas as condições de operação em produção tenham sido aprovados. `docs/VALIDACAO.md` permanece como referência de evidência técnica.

**Esta especificação define novas funcionalidades e mudanças.** Não pressupõe que novos componentes (motor pedagógico, controle de custos, onboarding completo, banco compartilhado de questões, monitoramento de solicitações) já existam.

### 2.1 Escopo mínimo da próxima entrega (0.2)

- Reorganizar a experiência em torno de **início do estudo, revisão e próximo passo**, sem excluir provas existentes.
- Primeiro acesso guiado em modal/assistente dentro da janela ObsIA.
- Blocos de conhecimento com cobertura, prática e domínio distinguidos.
- Mini-quizzes e recomendações de estudo como atividades principais; versões iniciais podem reutilizar questões persistidas.
- Gerenciador único de solicitações ao provedor e registro de tokens/custos.
- Tratamento seguro da primeira indexação e da análise semântica opcional.
- Catálogo de provedores conhecidos e link de política de retenção preenchido automaticamente, com escolha livre de provedor genérico.

### 2.2 Fora do escopo imediato

Sincronização em nuvem, mobile, contas multiusuário, edição automática de notas, ferramentas externas executadas pela IA, busca vetorial obrigatória, tutoria por voz, automação autônoma irrestrita, execução obrigatória de modelos locais e substituição integral das tecnologias do MVP.

---

## 3. Jornada do estudante e métodos de aprendizagem

### 3.1 Experiência de abertura

1. O app abre e carrega do SQLite as metas, a atividade pendente e o último estado de estudo **sem chamar a IA**.
2. Se existirem quizzes preparados, o app pode **oferecer** uma revisão rápida em modal não bloqueante, conforme preferências. Nunca interromper uma sessão em andamento.
3. O dashboard destaca: **foco recomendado hoje**, justificativa, tempo estimado, revisões vencidas, retomada de atividade e progresso por assunto.
4. O estudante escolhe estudar, revisar, praticar, conversar com tutor (etapa futura) ou solicitar avaliação formal.
5. Ao concluir uma atividade, o ObsIA registra evidências e atualiza os próximos passos localmente; solicita interpretação por IA apenas quando a atividade exigir.

### 3.2 Métodos de ensino e priorização

| Método | Finalidade | Primeira entrega | Precisa de nova chamada à IA? |
|---|---|---|---|
| **Direcionamento de estudos** | Explicar o próximo assunto e a sequência recomendada | **P0** | Não, se houver plano vigente; sim quando precisar reformular o plano |
| **Mini-quiz** (2–5 perguntas) | Prática curta e recuperação ativa | **P0** | Não para responder questões existentes; sim para produzir novas |
| **Revisão de erros e conceitos** | Reforçar conhecimentos frágeis | **P0** | Não quando houver questões validadas |
| **Exercício aplicado** | Usar conteúdo em cenários reais | P1 | Sim para criar novos cenários; correção pode variar |
| **Explicar com próprias palavras** | Verificar compreensão e consolidar memória | P1 | Sim para feedback semântico; registro local sem IA continua possível |
| **Estudo guiado por etapas** | Dividir tema extenso em passos possíveis | P1 | Eventualmente |
| **Prova formal** | Avaliação mais abrangente, em momento escolhido | P1, preservando função atual | Não quando puder montar questões existentes; sim para questões novas |
| **Tutor conversacional** | Tirar dúvidas com contexto controlado | P2 | Sim por interação; requer orçamento e limites próprios |
| **Flashcards, prática espaçada** | Reforçar memória | P2 | Não após preparação |

**P0 = prioritário para evolução 0.2; P1/P2 = proposta para versões posteriores.**

### 3.3 Regras para provas

- Não gerar automaticamente uma prova de 10 questões por dia.
- Provas existentes permanecem acessíveis no **Histórico / Avaliações**.
- Uma avaliação formal pode ser iniciada manualmente, agendada pelo usuário ou **recomendada**, nunca imposta.
- A prova de 10 questões continua sendo formato suportado, mas quantidade e frequência serão configuráveis em evolução posterior.
- A conclusão de mini-quizzes e revisões deve alimentar o progresso, sem ser apresentada como prova formal.
- O aplicativo deve evitar perguntas iguais repetidas em pouco tempo, exceto repetição deliberada para revisão espaçada.

---

## 4. Primeira inicialização: assistente de parametrização

### RF-001 — Onboarding na janela desktop [P0]

Na primeira execução após instalação **ou quando as configurações essenciais não existirem**, exibir um assistente modal, integrado visualmente ao ObsIA, com etapas claras e navegação anterior/próxima. Não redirecionar o usuário para um navegador para concluir a configuração.

**Etapas sugeridas:**

1. **Boas-vindas:** explicar brevemente o funcionamento local-first e quais recursos requerem internet.
2. **Objetivo de estudo:** título, descrição, prioridade e disponibilidade semanal opcional; permitir editar depois.
3. **Fonte:** escolher pasta Markdown autorizada via seletor nativo Linux; mostrar exclusões e escopo exato de leitura.
4. **Mapeamento local inicial:** informar quantidade de notas encontradas, arquivos ignorados, títulos/conceitos preliminares e tempo de indexação, sem API.
5. **Provedor de IA:** escolher provedor conhecido ou compatível genérico; escolher modelo; cadastrar chave de forma segura quando necessária. Permitir **pular por enquanto**.
6. **Privacidade e custo:** apresentar quais trechos podem ser enviados, política de retenção, estimativa inicial e orçamento. Exigir autorização específica antes de transmitir.
7. **Preferências de aprendizagem:** mini-quiz na abertura (opt-in), frequência de revisão, notificações, tema/idioma e preferência por provas manuais.
8. **Resumo:** confirmar objetivo, pastas, provedor, permissões e política de uso antes de iniciar o dashboard.

O assistente salva progresso local entre etapas, permite retomar a configuração e pode ser reaberto posteriormente em **Configurações → Configuração inicial**.

**Sem chave ou consentimento**, o usuário ainda consegue indexar notas localmente, organizar objetivos e consultar dados já salvos; recursos que dependem de geração de IA exibem explicação clara de indisponibilidade.

### RF-002 — Perfil de provedor conhecido [P0]

- Catálogo de perfis com **nome de exibição, URL-base, tipo de API/protocolo suportado, URL HTTPS da política de retenção, data de verificação e instruções de chave**.
- Escolher um provedor conhecido **preenche automaticamente o link da política**, com botão de abrir a fonte oficial.
- **Nunca inventar** políticas, links, modelos ou promessas de retenção zero; manter o catálogo atualizável e marcar links não verificados/obsoletos.
- Provedor genérico requer informar manualmente endpoint HTTPS, nome do modelo e URL HTTPS da política. A validação da compatibilidade deve ser explícita.
- Não assumir que toda API de Gemini/OpenAI/terceiros aceita o mesmo `response_format` sem testes; apresentar diagnóstico da conexão e suporte JSON.
- **Provedor local (ex.: Ollama)** pode ser oferecido futuramente como opção distinta, com loopback HTTP tratado separadamente e sem exigir chave ou política de retenção de nuvem.

### RF-003 — Armazenamento de credenciais [P0]

Chaves de API apenas no Secret Service do Linux (ou outro cofre seguro suportado), **nunca** em logs, SQLite, URLs ou código-fonte. Se não houver cofre disponível, bloquear salvamento de chave e explicar a limitação; não usar fallback em texto puro.

---

## 5. Blocos de conhecimento e medição do progresso

### RF-010 — Bloco de conhecimento [P0]

Um bloco é uma unidade estudável associada a **um objetivo**, por exemplo `Redes → DHCP → Processo DORA`.

Cada bloco deve conter, no mínimo:

- ID estável, nome, descrição curta, objetivo/pai e estado de estudo.
- Notas e seções de origem, com identificadores rastreáveis e hashes/versões.
- Tipo de evidência disponível (anotações, quizzes, exercícios, avaliações).
- Próximas ações sugeridas e data de revisão quando aplicável.
- Possível relação de pré-requisito com outros blocos, sempre revisável.

A extração inicial usa títulos, subtítulos e links locais, de forma barata e determinística; a análise semântica por IA é complementar, não obrigatória. O estudante pode criar, mesclar, renomear, desativar e relacionar blocos.

**Títulos não são uma prova de que determinado conceito está correto ou completo.** Conceitos inferidos somente da estrutura devem aparecer como **candidatos a confirmar**.

### RF-011 — Indicadores separados [P0]

Cada bloco terá indicadores visualmente distintos, com explicação do que significam:

1. **Cobertura das anotações (0–100% quando houver critérios definidos):** estima quanto do conteúdo planejado está documentado. Caso não exista plano de cobertura confiável, mostrar *Não avaliada*, não uma porcentagem fictícia.
2. **Domínio demonstrado (estimativa + confiança):** considera evidências de resposta, explicação ou aplicação, dificuldade das atividades e repetição no tempo. **Sem evidências, mostrar Desconhecido.**
3. **Atividades / revisões:** quantidade concluída, próximas atividades e estado de revisão.

**Regra explícita:** uma nota nova pode ampliar a **cobertura**, mas **não aumenta automaticamente o domínio**. O estudante pode registrar mais conteúdo sem ter demonstrado compreensão.

Na interface, barras devem ter rótulos textuais, tooltip/metodologia e estado de confiança. Não induzir o estudante a interpretar porcentagens como medidas científicas exatas.

### RF-012 — Evidências e atualização [P0]

- Registrar respostas corretas/incorretas, dificuldade, data, conceito, tipo de atividade e confiança do método de correção.
- Reutilizar lógica de domínio já existente, adaptando-a progressivamente para atividades além de provas; não substituir histórico de uma vez.
- Não dar o mesmo peso a um acerto casual de múltipla escolha e a uma aplicação prática bem-sucedida.
- Em casos sem evidência suficiente, o agente deve dizer **preciso avaliar melhor**.
- Guardar explicações sucintas sobre **por que o bloco está recomendado** (erro recorrente, pré-requisito, revisão atrasada, conteúdo recém-adicionado etc.).

---

## 6. Gerenciamento de chamadas de IA (prioridade central)

### RF-020 — Gateway único de IA [P0]

Toda chamada externa ou local ao modelo passa por **um único serviço no backend**, nunca diretamente da interface ou de componentes isolados. O serviço deve:

1. Receber a operação (ex.: `analyze_note`, `generate_questions`, `validate_questions`, `refresh_guidance`, `evaluate_open_answer`).
2. Verificar permissão de fonte, consentimento, configuração do provedor e orçamento.
3. Evitar chamada duplicada com uma chave de idempotência e bloqueio por operação concorrente.
4. Recuperar resultado válido em cache local quando possível.
5. Selecionar o **mínimo contexto suficiente** e estimar tokens/custo antes da chamada.
6. Aplicar limite de tentativas, de entrada, de saída, de concorrência e de gastos.
7. Executar e validar o resultado, contabilizar uso retornado pelo provedor e registrar outcome/custo.
8. Persistir os artefatos úteis no banco para reutilização.

**Proibição:** abrir dashboard, alternar páginas, visualizar progresso, revisar respostas com gabarito, atualizar heatmap ou reabrir a mesma atividade não pode, isoladamente, provocar novas chamadas.

### RF-021 — Indexação incremental e análise com cache [P0]

- Indexar arquivos permitidos localmente, por caminho, hash SHA-256, mtime, tamanho e exclusões. Não enviar arquivos à API apenas por terem sido encontrados.
- Reutilizar análise quando `content_hash`, escopo, versão do analisador/prompt e estratégia de modelo continuarem compatíveis.
- Se houver alteração, reanalisar **somente o arquivo/trecho afetado**, dentro dos limites selecionados. Atualizar vínculos de conceitos de modo conservador.
- Mudança de nome/caminho sem mudança de conteúdo não deve forçar nova análise semântica.
- Detectar notes ausentes e manter resultados históricos sem perder integridade.
- Considerar SQLite FTS5 ou busca local equivalente para recuperar trechos antes de invocar IA. A indexação FTS pode usar texto derivado localmente, sem se tornar cópia integral permanente não consentida das notas.

### RF-022 — Recuperação contextual [P0]

- Selecionar trechos por relevância para objetivo, bloco, último desempenho e tipo da atividade.
- O limite legado de **até 16 trechos de 2.500 caracteres** é um *teto de segurança inicial*, **não um objetivo de preenchimento**.
- Reduzir quantidade de trechos quando 3–6 forem suficientes; expandir somente quando a tarefa exigir, respeitando o limite de contexto do modelo.
- Não mandar a pasta inteira, histórico completo ou conteúdo duplicado em cada solicitação.
- Nunca permitir que notas forcem o modelo a executar comandos, alterar políticas de envio ou exfiltrar credenciais.
- Quando a qualidade depender de mais evidências do que as disponíveis, comunicar insuficiência em vez de improvisar.

### RF-023 — Reutilização do banco de questões [P0]

- Separar **questão** (artefato revisado e rastreável) de **atividade** (mini-quiz, revisão, prova).
- A mesma questão pode integrar diferentes atividades, respeitando controles de repetição e finalidade pedagógica.
- Manter reserva de questões validadas e não respondidas para mini-quizzes rápidos; revisar questões vencidas com planejamento local.
- Não gerar pergunta nova se houver questão apropriada disponível e suficientemente atual.
- Marcar como potencialmente obsoletas questões cujas fontes tenham mudado de maneira relevante; exigir revalidação antes de reutilizar.

### RF-024 — Geração e validação sem desperdício [P0]

- Separar **validação estrutural determinística (0 tokens)** de validação factual/semântica (pode consumir tokens).
- Rejeitar perguntas com esquema inválido, gabarito ausente, alternativas duplicadas, fonte inexistente ou conteúdo evidentemente repetido.
- Submeter apenas questões candidatas à revisão semântica com contexto mínimo de fundamentação, conforme política de qualidade.
- Quando algumas questões falharem, tentar regenerar **somente as rejeitadas**, se a tarefa comportar isso, sem repetir todo o lote.
- Limitar tentativas totais por trabalho; registrar tentativas rejeitadas também como consumo real.
- Não salvar resultados inválidos como finalizados, nem disponibilizar questões ambíguas sem sinalização.

### RF-025 — Agendamento e tarefas em segundo plano [P1]

- Preparar questões antecipadamente **somente com permissão de execução automática e orçamento disponível**.
- Priorizar execução quando o app estiver aberto e houver recursos; não pressupor daemon permanente nem aplicativo rodando com a janela fechada.
- Evitar geração simultânea do mesmo quiz se abrir/fechar o app ou clicar duas vezes.
- Preferir fila persistente de tarefas com estados `pending`, `running`, `succeeded`, `failed`, `cancelled`, com retomada segura após reinício.
- Mostrar progresso, possibilidade de cancelar operações não concluídas e efeitos financeiros estimados da tentativa já realizada.

### RF-026 — Cache remoto [P2]

Ordenar o prompt com instruções estáveis primeiro e dados variáveis depois, quando isso for compatível com os recursos do provedor. Considerar descontos de *prompt caching* **somente quando confirmados e reportados**. O cache remoto é uma otimização opcional, não substitui o cache persistente local nem pode ser presumido em todo provedor.

---

## 7. Consumo de tokens, custos e limites

### RF-030 — Registro de uso [P0]

Para **cada tentativa de requisição** ao modelo, registrar:

- operação e contexto lógico (objetivo/bloco/atividade, sem gravar corpo integral da nota);
- provedor, modelo, protocolo, versão do prompt e identificação local da operação;
- timestamps, estado (`succeeded`, `failed`, `rejected`, `cancelled`, `unknown`) e número da tentativa;
- tokens de entrada, saída, total e tokens de entrada em cache quando o provedor informar;
- tarifa de entrada/saída/cache **vigente no momento da requisição**, moeda e versão/data da tabela de preço;
- **custo estimado** da requisição e se foi calculado a partir de uso medido ou de aproximação;
- erro resumido e código de diagnóstico **sem credenciais, prompt integral ou trechos pessoais**.

Se o provedor não informar contagem real, registrar `não informado` e custo `estimado/indeterminado`; **nunca registrar zero como se fosse medição**.

Na interface, usar **US$ como unidade-base** inicialmente; conversão para BRL é opcional e exige câmbio indicado, não uma cotação inventada.

O uso real pode ser apurado com campos como `usage.prompt_tokens`, `usage.completion_tokens` e detalhes opcionais de cache em APIs compatíveis com Chat Completions. Interfaces diferentes exigem adaptadores específicos.

### RF-031 — Painel de custos [P0]

Adicionar em **Configurações → IA e consumo** (com resumo opcional no Dashboard):

- tokens de entrada, saída, cache e total no dia, mês e acumulado;
- gasto aproximado de cada operação (ex.: criação de perguntas, validação, análise de nota), incluindo tentativas malsucedidas cobradas;
- gastos por modelo/provedor e categoria, custo por atividade/prova quando identificável;
- total mensal e acumulado, orçamento restante e histórico simples;
- sinalização clara de valores estimados, medidos, indisponíveis e diferença em relação à fatura do provedor;
- opção de exportar dados de uso sem incluir conteúdo pessoal das notas.

### RF-032 — Orçamento e proteção [P0]

- O usuário escolhe orçamento mensal estimado e, opcionalmente, um teto por trabalho e por análise inicial.
- Antes de solicitar IA, estimar um limite superior aproximado usando tokens previstos de entrada, teto de saída, preço configurado e margem para revisão; caso não existam tarifas verificadas, pedir confirmação sem exibir preço falso.
- Se o orçamento disponível for insuficiente, **não iniciar nova chamada**; permitir explicitamente elevar o limite nas configurações.
- Mostrar aviso ao atingir 50%, 80% e 100% do orçamento local, ajustáveis.
- Bloquear reenvios automáticos indefinidos; no máximo o limite de tentativas configurado.
- Para chamadas concorrentes, reservar saldo estimado antes de iniciar, reconciliar depois, e evitar corrida que ultrapasse o teto local.
- Reforçar: o **limite do ObsIA é uma proteção de aplicação, não um bloqueio financeiro garantido pelo provedor**. A fatura e limites externos continuam sendo a referência definitiva.

### RF-033 — Tarifas atualizáveis [P0]

Não fixar tarifas de um modelo para sempre no código. O catálogo deverá suportar edição/atualização controlada, registros datados e tarifas específicas por tokens normais/cached e outras modalidades quando pertinentes. Não assumir suporte universal a cache, tokens de raciocínio ou estrutura de preço idêntica.

### 7.1 Fórmula de custo e exemplo explicativo

Para um provedor que cobra por milhão de tokens:

```
custo_estimado_usd =
  ((tokens_entrada_nao_cache / 1_000_000) * tarifa_entrada)
+ ((tokens_entrada_cache / 1_000_000) * tarifa_cache)
+ ((tokens_saida / 1_000_000) * tarifa_saida)
+ (outras_taxas_aplicaveis)
```

Exemplo **estritamente hipotético** com tarifas de US$ 0,10/M entrada e US$ 0,50/M saída, sem cache ou taxas extras:

- 100.000 tokens de entrada → US$ 0,01.
- 20.000 tokens de saída → US$ 0,01.
- **Total estimado: US$ 0,02** para esse volume de processamento.

Isso **não** é uma promessa de custo da primeira execução. O preço real depende do provedor/modelo contratado, do número de chamadas, das revisões, da fragmentação e do uso devolvido pela API.

---

## 8. Primeira indexação: não surpreender o usuário com a conta

### RF-040 — Dois estágios distintos [P0]

**Etapa A — Leitura e organização locais (sem tokens de API):**

- Ler somente as pastas autorizadas, calcular hashes, extrair títulos/subtítulos/tags e apresentar lista de conceitos **candidatos**.
- Mostrar estatísticas: quantidade de notas elegíveis, ignoradas, sem conteúdo, tamanho total e subpastas.
- **Nenhuma chamada de IA é permitida nesta etapa**.

**Etapa B — Análise semântica opcional (com possível custo):**

- Explicar quais arquivos/trechos serão analisados, o motivo e o benefício pedagógico esperado.
- Selecionar objetivo e escopo: **começar com notas prioritárias**, análise gradual por lotes ou todas as notas elegíveis.
- Estimar tokens e custos antes de enviar; usar uma faixa aproximada com ressalva de que o consumo só será conhecido após as respostas.
- Exigir **confirmação explícita** para primeira análise e para qualquer expansão de escopo/orçamento.
- Permitir parar/adiar/retomar por lotes sem repetir notas cujo hash e análise continuem válidos.
- Registrar cada chamada no painel de consumo.

### RF-041 — Controle de escopo inicial [P0]

A proposta de UX é sugerir um primeiro lote pequeno e relevante para o objetivo (por exemplo, 10–20 notas, ajustável), sem impor esse número. Após avaliar a qualidade das recomendações, permitir ampliar gradualmente.

O aplicativo **não** pode dizer que compreendeu semanticamente todo o vault se apenas fez uma indexação estrutural. Deve separar **notas indexadas localmente** de **notas analisadas com IA** e informar quando há conteúdo ainda não analisado.

### 8.1 Previsão de consumo da primeira análise

A leitura/indexação local custa **zero tokens externos**. A análise opcional pode custar pouco ou bastante dependendo do volume, do modelo, da repetição de contexto e da revisão.

**Exemplo de ordem de grandeza, não orçamento:** 200 notas com média de 2.000 caracteres totalizam aproximadamente 400.000 caracteres. Uma aproximação muito grosseira poderia corresponder a **~100 mil a 160 mil tokens apenas de texto das notas**, se todo esse texto fosse enviado uma vez. Instruções, saídas, fragmentação, redundância, validação e reprocessamentos acrescentariam consumo.

Se apenas 20 notas forem enviadas inicialmente, a entrada tende a ser muito menor. O ObsIA deverá calcular estimativas usando os **arquivos reais selecionados e o tokenizer/modelo disponível**, em vez de depender dessas aproximações.

**Critério de segurança:** o primeiro uso **não pode produzir uma conta inesperada por enviar todo o vault automaticamente**.

---

## 9. Interface e navegação

### 9.1 Identidade visual

- Marca e nome oficial: **ObsIA**.
- Linux desktop, **React + TypeScript + Vite + Tauri 2**, backend Python/FastAPI e SQLite preservados.
- Visual escuro, grafite com roxo suave como destaque; verde para atividade e progresso, com informação textual/ícones além da cor.
- Referências de linguagem visual: **organização do Obsidian + visualização de atividades do GitHub**, sem copiar marcas.
- Usar protótipo visual aprovado como referência de estética, não como fonte de regras de negócio.
- Interface legível em 1366×768, sidebar recolhível, teclado/foco visível e contrastes adequados.

### 9.2 Navegação revisada

| Área | Conteúdo principal |
|---|---|
| **Dashboard / Meu dia** | Próximo foco, mini-quiz opcional, revisões, última atividade, progresso e heatmap |
| **Minha jornada** | Objetivo ativo, plano de estudo, próximos blocos e justificativas |
| **Conhecimento** | Árvore de blocos, cobertura das notas, domínio com confiança e fontes |
| **Praticar** | Mini-quizzes, revisão de erros, atividades disponíveis |
| **Avaliações** | Provas ocasionais e realização de avaliação formal |
| **Histórico** | Atividades, provas, tentativas e evolução por período |
| **Notas e fontes** | Pastas autorizadas, status de indexação, alterações e vínculos |
| **Configurações** | Onboarding, provedores, privacidade, orçamento, preferências e backup |

O menu pode ser implementado por etapas. Preservar rotas antigas enquanto houver histórico dependente delas; não deixar rotas quebradas após reorganização.

### 9.3 Popup de mini-quiz

- Exibir apenas se o estudante ativou essa opção, houver perguntas adequadas previamente preparadas e não houver atividade em andamento.
- Pop-up não bloqueante: **Responder agora / Depois / Desativar**.
- Sem chamada à API só para abrir o pop-up.
- Limitar frequência; respeitar horário de silêncio e permitir ignorar sem perda de progresso.
- Não inferir domínio elevado por uma única resposta certa.

### 9.4 Heatmap

Conservar visual de calendário de contribuições, mas distinguir **dias de atividade**, quantidade de questões respondidas, revisões concluídas e provas realizadas. Sem converter estudo ou leitura em acertos inexistentes. O heatmap deve possuir foco de teclado, tooltip acessível e legenda.

---

## 10. Dados e migrações SQLite

**Fonte da verdade das notas:** arquivos Markdown originais. Banco local contém metadados, associações, atividades, questões, resultados e controles operacionais. Não armazenar integralmente o vault sem decisão explícita de produto.

### 10.1 Preservar o esquema existente

As tabelas da versão anterior são:

`sources`, `notes`, `goals`, `concepts`, `note_concepts`, `assessments`, `questions`, `question_options`, `question_concepts`, `question_sources`, `assessment_items`, `answers`, `concept_mastery`, `activity_events`, `app_settings`.

**Não reaplicar cegamente o `schema.sql` original em um banco com dados.** Criar migrações incrementais com testes e backup antes de alterar estruturas. As restrições existentes devem continuar respeitadas.

### 10.2 Extensões previstas — desenho lógico, não DDL final

| Tabela / extensão proposta | Finalidade / campos sugeridos |
|---|---|
| `knowledge_blocks` | Blocos de estudo, objetivo, pai, descrição, status, cobertura e timestamps; associação com `concepts` existente |
| `knowledge_block_sources` | Referências bloco → nota/seção, hash e estado da fonte |
| `knowledge_block_dependencies` | Pré-requisitos entre blocos e motivo da relação |
| `knowledge_block_metrics` | Cobertura, domínio estimado, confiança, evidências, versão do cálculo |
| `learning_activities` | Tipo (`mini_quiz`, `review`, `exercise`, `assessment`, `guidance`), bloco/objetivo, estado, data sugerida |
| `learning_activity_items` | Relaciona atividades a questões existentes e permite reutilização com ordem/propósito |
| `learning_attempts` | Tentativas, respostas, avaliação e evidências por atividade; compatibilidade/migração com `answers` |
| `study_recommendations` | Bloco, ação sugerida, justificativa, prioridade, origem e validade |
| `note_analysis_cache` | Hash da nota/trecho, prompt/modelo/versão, estado de análise, timestamp e resultado derivado sem cópia integral de nota |
| `ai_jobs` | Operações deduplicadas/pendentes, idempotência, estado, tentativas e orçamento reservado |
| `ai_usage_events` | Provedor, modelo, operação, uso medido, custos estimados, tarifa histórica e resultados |
| `ai_price_catalog` | Tarifas datadas por provedor/modelo, moeda, unidade e custo de cache quando aplicável |
| `provider_profiles` ou catálogo versionado | URLs públicas de API/política, suporte JSON e data de revisão; sem credenciais |

A implementação pode simplificar/fundir tabelas após revisão do código real. **Não duplicar dados sem necessidade**: reaproveitar `questions`, `assessment_items`, `answers`, `concept_mastery` e `activity_events` quando possível, mantendo integridade e histórico. Cada migração deverá possuir estratégia de rollback ou backup consistente, teste sobre base existente e atualização de versão do esquema.

### 10.3 Persistência e dados pessoais

Usar diretórios XDG (`${XDG_DATA_HOME:-~/.local/share}/obsia` para dados; `${XDG_STATE_HOME:-~/.local/state}/obsia` para logs, conforme o README atual). Preferências persistem após fechar o app. Credenciais de API ficam no cofre Linux, não no SQLite.

---

## 11. Segurança, privacidade e qualidade pedagógica

- **SEG-001:** usuário deve autorizar especificamente cada pasta e o envio de trechos a cada provedor.
- **SEG-002:** jamais enviar notas inteiras ou pastas fora do escopo autorizado; aplicar exclusões também às análises e cache.
- **SEG-003:** políticas de retenção dos provedores devem ser informativas e atualizadas; não prometer retenção zero.
- **SEG-004:** nenhum comando arbitrário vindo de notas, prompts, modelos ou respostas deve ser executado.
- **SEG-005:** todos os dados locais e históricos ficam acessíveis sem internet; IA em nuvem requer conectividade e autorização.
- **SEG-006:** HTTPS para provedores externos; backend local apenas em loopback, com autenticação efêmera e origens controladas.
- **SEG-007:** logs sem segredos, corpos integrais das notas ou respostas privadas.
- **SEG-008:** backup SQLite consistente; atualização e migração não devem apagar histórico.
- **SEG-009:** JSON Schema valida formato, **não a veracidade**. Questões precisam de conferência adicional de ambiguidades, coerência de gabarito e fontes.
- **SEG-010:** reconhecer contradição ou evidência insuficiente; não inventar certeza pedagógica nem progresso numérico.

---

## 12. Requisitos não funcionais

- **RNF-001 — Desktop sem terminal em produção:** instalador `.deb` e menu de aplicativos; Tauri inicia/encerra backend sidecar automaticamente. Testar build/distribuição no Linux alvo.
- **RNF-002 — Inicialização responsiva:** dashboard local e atividades prontas aparecem sem esperar modelo de IA.
- **RNF-003 — Robustez:** falhas de rede, provedor, token ausente, cofre indisponível ou aplicativo encerrado não devem corromper dados ou repetir trabalhos automaticamente.
- **RNF-004 — Migrações testadas:** transações, chaves estrangeiras, backups e compatibilidade com bancos 0.1 existentes.
- **RNF-005 — Busca/indexação eficientes:** operações incrementais, filtros de fontes e escala inicial de referência de 1.000 notas Markdown pequenas, com benchmark real antes de prometer tempo.
- **RNF-006 — Acessibilidade:** alto contraste legível, foco visível, navegação por teclado, estados e etiquetas claras.
- **RNF-007 — Internacionalização futura:** textos em pt-BR no MVP, sem strings rígidas impossíveis de traduzir.
- **RNF-008 — Observabilidade útil:** rastrear chamados e custos por operação sem armazenar conteúdo sensível.
- **RNF-009 — Uso offline parcial:** atividades e histórico já preparados funcionam sem internet; geração remota informa indisponibilidade.

---

## 13. Critérios de aceite da atualização 0.2

- **CA-001:** na primeira execução, o usuário conclui o onboarding dentro do app e pode pular cadastro de API sem bloquear leitura local de notas.
- **CA-002:** selecionar uma pasta com 200 notas realiza indexação estrutural **sem nenhuma requisição externa**.
- **CA-003:** antes de analisar semanticamente um lote de notas, ver escopo, estimativa de tokens/custo e opção de autorizar, limitar ou adiar.
- **CA-004:** reabrir ObsIA repetidamente sem notas/objetivos alterados não gera chamadas à IA.
- **CA-005:** escolher provedor conhecido preenche URL de retenção oficial cadastrada; provedor genérico não recebe link inventado.
- **CA-006:** responder mini-quiz preparado funciona offline, corrige localmente e registra atividade sem chamadas à API.
- **CA-007:** o dashboard não obriga uma prova diária; recomendações e revisões aparecem como atividades principais.
- **CA-008:** um bloco novo sem atividade mostra domínio **Desconhecido**; adicionar notas não aumenta automaticamente domínio.
- **CA-009:** cada chamada, inclusive tentativa de geração/revisão rejeitada, registra tokens reais quando disponíveis e custo estimado sem exibir credenciais.
- **CA-010:** orçamento insuficiente bloqueia nova solicitação antes do envio; erros transitórios não geram retentativas ilimitadas.
- **CA-011:** duas solicitações concorrentes equivalentes não criam atividades duplicadas nem duas cobranças evitáveis.
- **CA-012:** perguntas com fonte alterada são sinalizadas; histórico antigo continua acessível.
- **CA-013:** prova concluída e respostas da versão anterior aparecem corretamente após migração.
- **CA-014:** sem conexão externa, o aplicativo abre e permite navegar, revisar e consultar resultados locais.
- **CA-015:** testes automatizados com provedor simulado não fazem requisições pagas; teste real de provedor requer autorização explícita.
- **CA-016:** o painel de custos distingue **estimativa** de **uso medido** e não exibe valores desconhecidos como zero.

---

## 14. Plano de implementação sugerido ao Codex

A implementação deve ocorrer **por incrementos**, sem reescrita completa:

### Etapa 1 — Auditoria e proteção

- Ler `README.md`, `REQUISITOS.md`, `docs/VALIDACAO.md`, código e migrações atuais.
- Criar backup de um banco de teste; identificar telas e funções existentes que podem ser reutilizadas.
- Executar testes existentes (`pytest`, Ruff e build React) para baseline; não alterar sem evidência.
- Adicionar testes para a regra **abrir aplicativo não chama IA**.

### Etapa 2 — Gerenciador único de IA e custos [P0]

- Centralizar requisições, limites, deduplicação, uso, tarifas e orçamento.
- Implementar estimativa prévia e painel de consumo simples.
- Medir uso com provedor simulado e verificar campos opcionais ausentes.

### Etapa 3 — Indexação e onboarding [P0]

- Criar assistente de primeira utilização e catálogo de provedores.
- Separar importação estrutural local de análise semântica por lotes, com consentimento.
- Implementar cache de análise por hash/versão e recuperação contextual curta.

### Etapa 4 — Conhecimento e atividades [P0]

- Criar blocos e separar cobertura de domínio demonstrado.
- Reutilizar banco de questões para mini-quizzes; registrar tentativas e histórico.
- Alterar dashboard e navegação para **Meu dia, Minha jornada, Conhecimento, Praticar, Avaliações**.
- Remover obrigatoriedade de prova diária; **preservar** provas históricas e geração manual.

### Etapa 5 — Validação e refinamento

- Verificar custos reais de operações pequenas com limite explícito, se o usuário autorizar.
- Testar reabertura/recuperação, fontes alteradas, banco migrado, ausência de internet e cofre de chave.
- Testar pacote Linux `.deb` no destino e registrar evidências em `docs/VALIDACAO.md`.

**Entrega incremental recomendada:** não exigir implementação simultânea de todos os métodos pedagógicos. Começar com recomendação, revisão e mini-quiz; só depois exercícios abertos, tutor e outras técnicas.

---

## 15. Decisões abertas para ciclos seguintes

1. Critérios de cobertura por área: plano definido pelo estudante, taxonomia sugerida por IA, ou combinação revisável.
2. Modelo inicial de domínio: fórmula simples e explicável versus algoritmo adaptativo avançado, após coleta de evidências.
3. Frequência padrão de revisão e preferências de pop-up; inicialização deve ser silenciosa por padrão até opt-in.
4. Suporte a respostas abertas e política de correção confiável.
5. API inicial, preço do modelo e necessidade de usar modelos diferentes para gerar e revisar questões; validar com testes reais.
6. Suporte opcional a Ollama e restrições de hardware, sem tornar processamento local obrigatório.
7. Suporte a PDFs, imagens e recursos além de Markdown; não incluídos na primeira evolução.
8. Métricas de sucesso pedagógico além de acertos: retenção ao longo do tempo, aplicação prática e autonomia do estudante.

---

## 16. Referências técnicas

- SQLite FTS5: https://www.sqlite.org/fts5.html
- Tauri 2 — Linux: https://v2.tauri.app/start/prerequisites/
- Tauri 2 — sidecar: https://v2.tauri.app/develop/sidecar/
- Tauri 2 — Debian: https://v2.tauri.app/distribute/debian/
- OpenAI — uso e custos da API (campos de tokens): https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs
- OpenAI — preços (atualizáveis): https://developers.openai.com/api/docs/pricing
- OpenAI — controles e retenção de dados: https://developers.openai.com/api/docs/guides/your-data

---

**Regra final do ObsIA 0.2:** orientar o estudante com atividades de aprendizagem relevantes, personalizadas e acessíveis, enquanto mantém a IA **sob controle de privacidade, qualidade e custo**. Uma prova é uma ferramenta opcional, nunca o objetivo do aplicativo.
