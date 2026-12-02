import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import { open } from "@tauri-apps/plugin-dialog";
import { api, connect, native } from "./api";
import type { State, Exam, Source, Provider, Concept } from "./types";

const navigation = [
  ["dashboard", "◫", "Visão geral"],
  ["exam", "▤", "Prova de hoje"],
  ["history", "◷", "Histórico"],
  ["knowledge", "◇", "Conhecimento"],
  ["notes", "▱", "Notas e fontes"],
  ["settings", "⚙", "Configurações"],
] as const;
const status = (s: string) =>
  ({ ready: "Disponível", in_progress: "Em andamento", finished: "Concluída" })[
    s
  ] || s;
const dateLabel = (d: string) =>
  new Date(d + "T12:00:00").toLocaleDateString("pt-BR", {
    day: "numeric",
    month: "short",
  });
const pct = (value: number | null) =>
  value === null ? "Desconhecido" : `${Math.round(value * 100)}%`;
function Card({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return <section className={`card ${className}`}>{children}</section>;
}
function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="empty">
      <span aria-hidden>◇</span>
      <p>{children}</p>
    </div>
  );
}
function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}

export default function App() {
  const [connected, setConnected] = useState(false),
    [state, setState] = useState<State | null>(null),
    [page, setPage] = useState("dashboard");
  const [error, setError] = useState(""),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false),
    [collapsed, setCollapsed] = useState(false);
  const [exam, setExam] = useState<Exam | null>(null),
    [position, setPosition] = useState(0),
    [saving, setSaving] = useState(false),
    [confirm, setConfirm] = useState(false);
  const [preview, setPreview] = useState<{
      id: number;
      title: string;
      content: string;
    } | null>(null),
    [report, setReport] = useState<number | null>(null);
  const automatic = useRef("");
  async function refresh() {
    const data = await api<State>("/state");
    setState(data);
    return data;
  }
  async function run(action: () => Promise<void>) {
    setError("");
    setMessage("");
    setBusy(true);
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Falha inesperada.");
    } finally {
      setBusy(false);
    }
  }
  async function attach(value?: { url: string; token: string }) {
    await connect(value);
    await refresh();
    setConnected(true);
  }
  useEffect(() => {
    if (native) void run(() => attach());
  }, []);
  useEffect(() => {
    if (
      !state ||
      !connected ||
      !state.goal ||
      !state.provider.consent ||
      !state.notes.some((n) => !n.missing_at && n.source_enabled)
    )
      return;
    const key = `${state.goal.id}:${state.today}`;
    if (automatic.current === key || state.today_exam) return;
    automatic.current = key;
    void run(async () => {
      await api("/assessments/daily", "POST");
      await refresh();
      setMessage("Sua prova de hoje está pronta.");
    });
  }, [
    connected,
    state?.goal?.id,
    state?.provider.consent,
    state?.notes.length,
    state?.today,
  ]);
  async function loadExam(id: number) {
    setExam(await api<Exam>(`/assessments/${id}`));
    setPosition(0);
    setConfirm(false);
    setPage("exam");
  }
  async function daily() {
    await run(async () => {
      if (state?.today_exam) await loadExam(state.today_exam);
      else {
        const next = await api<Exam>("/assessments/daily", "POST");
        setExam(next);
        setPosition(0);
        setPage("exam");
        await refresh();
      }
    });
  }
  async function viewNote(id: number) {
    await run(async () =>
      setPreview({
        id,
        ...(await api<{ title: string; content: string }>(`/notes/${id}`)),
      }),
    );
  }
  async function choose(key: string) {
    if (!exam || saving) return;
    setSaving(true);
    setError("");
    const current = exam.items[position];
    try {
      await api(`/assessments/${exam.id}/answers/${current.id}`, "PUT", {
        selected: key,
      });
      setExam({
        ...exam,
        status: "in_progress",
        items: exam.items.map((i) =>
          i.id === current.id ? { ...i, selected: [key] } : i,
        ),
      });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }
  async function finish() {
    if (!exam) return;
    await run(async () => {
      setExam(
        await api(`/assessments/${exam.id}/finish`, "POST", {
          confirm_unanswered: true,
        }),
      );
      setConfirm(false);
      await refresh();
    });
  }
  if (!connected)
    return (
      <div className="welcome">
        <div className="brand">
          <b className="logo">o</b> ObsIA
        </div>
        <h1>
          Seu conhecimento.
          <br />
          <em>Um próximo passo.</em>
        </h1>
        <p>
          Conecte suas notas a um ciclo de estudo, avaliação e revisão. Seus
          dados ficam neste computador.
        </p>
        <Card>
          <h2>
            {native
              ? "Iniciando o serviço local…"
              : "Conexão de desenvolvimento"}
          </h2>
          {!native && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                void run(() =>
                  attach({
                    url: String(f.get("url")),
                    token: String(f.get("token")),
                  }),
                );
              }}
            >
              <Field label="Endereço informado pelo backend">
                <input
                  name="url"
                  required
                  placeholder="http://127.0.0.1:porta"
                />
              </Field>
              <Field label="Token da sessão local">
                <input
                  type="password"
                  name="token"
                  required
                  autoComplete="off"
                />
              </Field>
              <button className="primary" disabled={busy}>
                Conectar
              </button>
              <p className="muted">
                Execute .venv/bin/python backend/run.py e use os dados exibidos
                no terminal. O token fica apenas na memória desta janela.
              </p>
            </form>
          )}
          {native && (
            <button disabled={busy} onClick={() => void run(() => attach())}>
              Tentar novamente
            </button>
          )}
        </Card>
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
      </div>
    );
  if (!state) return <p role="status">Carregando seus estudos…</p>;
  const done = state.history.filter((h) => h.status === "finished");
  const configured = !!state.goal && state.sources.length > 0;
  const current = exam?.items[position];
  const finished = exam?.status === "finished";
  return (
    <div className={`app ${collapsed ? "collapsed" : ""}`}>
      <aside className="sidebar">
        <div className="brand">
          <b className="logo">o</b>
          {!collapsed && (
            <span>
              ObsIA<small>ESPAÇO DE ESTUDO</small>
            </span>
          )}
        </div>
        <button
          className="collapse"
          aria-label={collapsed ? "Expandir navegação" : "Recolher navegação"}
          onClick={() => setCollapsed(!collapsed)}
        >
          {collapsed ? "→" : "←"}
        </button>
        <div className="nav-label">{!collapsed && "SEU APRENDIZADO"}</div>
        <nav>
          {navigation.map(([id, icon, label]) => (
            <button
              key={id}
              title={label}
              aria-current={page === id ? "page" : undefined}
              className={page === id ? "active" : ""}
              onClick={() => {
                setPage(id);
                if (
                  id === "exam" &&
                  state.today_exam &&
                  exam?.id !== state.today_exam
                )
                  void run(() => loadExam(state.today_exam!));
              }}
            >
              <span aria-hidden>{icon}</span>
              {!collapsed && label}
              {id === "exam" && state.today_exam && !collapsed && <i />}
            </button>
          ))}
        </nav>
        <div className="local-status">
          <span className="dot" />
          {!collapsed && (
            <span>
              Dados locais<small>Seu espaço, no seu computador</small>
            </span>
          )}
        </div>
      </aside>
      <div className="workspace">
        <header>
          <div>
            <span className="muted">Meu espaço</span>
            <span className="separator">/</span>
            {navigation.find((n) => n[0] === page)?.[2]}
          </div>
          <button className="goal-chip" onClick={() => setPage("settings")}>
            ◇ {state.goal?.title || "Definir objetivo"}
          </button>
        </header>
        <main>
          <div className="page-title">
            <div>
              <span className="eyebrow">
                APRENDER É CONSTRUIR, UM DIA DE CADA VEZ
              </span>
              <h1>
                {page === "dashboard"
                  ? "Seu próximo aprendizado."
                  : page === "exam" && finished
                    ? "Cada resposta ensina."
                    : navigation.find((n) => n[0] === page)?.[2]}
              </h1>
              <p className="muted">
                {page === "dashboard"
                  ? "Transforme suas anotações em conhecimento que fica."
                  : page === "knowledge"
                    ? "Conceitos extraídos das notas. Você decide o que faz parte do objetivo."
                    : page === "notes"
                      ? "Arquivos originais preservados. Apenas leitura, sempre."
                      : page === "history"
                        ? "Seu caminho de estudo, registrado neste computador."
                        : page === "settings"
                          ? "Seu objetivo, suas fontes e o controle sobre a IA."
                          : "Uma questão de cada vez. As respostas são salvas ao selecionar."}
              </p>
            </div>
            <span className="date">{dateLabel(state.today)}</span>
          </div>
          {error && (
            <div role="alert" className="banner error">
              {error}
              <button aria-label="Fechar erro" onClick={() => setError("")}>
                ×
              </button>
            </div>
          )}
          {message && (
            <div role="status" className="banner success">
              {message}
            </div>
          )}
          {busy && (
            <div role="status" className="banner">
              Processando… A geração pode levar alguns minutos. Você pode
              consultar os dados já salvos.
            </div>
          )}
          {!configured && page === "dashboard" && (
            <Card className="onboarding">
              <span className="eyebrow">BEM-VINDO AO SEU ESPAÇO</span>
              <h2>Comece com o que você já estuda.</h2>
              <p>
                1. Cadastre um objetivo · 2. Autorize uma pasta Markdown · 3.
                Revise os conceitos e configure a IA.
              </p>
              <button className="primary" onClick={() => setPage("settings")}>
                Configurar meu espaço →
              </button>
            </Card>
          )}
          {page === "dashboard" && (
            <div className="dashboard-grid">
              <div>
                <section className="hero">
                  <span className="badge">SUA ROTINA DE APRENDIZADO</span>
                  <h2>
                    {state.today_exam
                      ? "A prova de hoje está à sua espera."
                      : "Um pequeno passo. Mais clareza."}
                  </h2>
                  <p>
                    10 questões a partir das suas notas.
                    <br />
                    Descubra o que já sabe e o que merece outra leitura.
                  </p>
                  <button
                    className="primary"
                    onClick={() => void daily()}
                    disabled={busy || !configured}
                  >
                    {state.today_exam
                      ? "Abrir prova de hoje"
                      : "Preparar prova de hoje"}{" "}
                    <span>↗</span>
                  </button>
                  <div className="orbit" aria-hidden>
                    <span>◇</span>
                  </div>
                </section>
                <div className="metrics">
                  <Card>
                    <span>Notas disponíveis</span>
                    <strong>
                      {
                        state.notes.filter(
                          (n) => !n.missing_at && n.source_enabled,
                        ).length
                      }
                    </strong>
                    <small>Fontes do seu estudo</small>
                  </Card>
                  <Card>
                    <span>Conceitos</span>
                    <strong>
                      {state.concepts.filter((c) => c.enabled).length}
                    </strong>
                    <small>Revisáveis por você</small>
                  </Card>
                  <Card>
                    <span>Provas concluídas</span>
                    <strong>{done.length}</strong>
                    <small>Evidências observadas</small>
                  </Card>
                </div>
                <Card>
                  <div className="section-heading">
                    <h2>Consistência que se constrói</h2>
                    <span className="muted">Últimas 26 semanas</span>
                  </div>
                  <Heatmap state={state} />
                </Card>
                <Card>
                  <div className="section-heading">
                    <h2>Seu percurso recente</h2>
                    <button
                      className="text-button"
                      onClick={() => setPage("history")}
                    >
                      Ver histórico ↗
                    </button>
                  </div>
                  {state.history.length ? (
                    <HistoryList
                      history={state.history.slice(0, 4)}
                      onOpen={(id) => void run(() => loadExam(id))}
                    />
                  ) : (
                    <Empty>
                      Seu primeiro resultado começa com uma avaliação. Nenhuma
                      atividade será inventada aqui.
                    </Empty>
                  )}
                </Card>
              </div>
              <div>
                <Card className="goal-card">
                  <span className="eyebrow">OBJETIVO ATIVO</span>
                  <span className="large-icon">◇</span>
                  <h2>{state.goal?.title || "Onde você quer chegar?"}</h2>
                  <p>
                    {state.goal?.description ||
                      (state.goal
                        ? "Seu objetivo orienta os conceitos e as próximas avaliações."
                        : "Defina um objetivo para orientar suas próximas avaliações.")}
                  </p>
                  <button onClick={() => setPage("settings")}>
                    Gerenciar objetivo →
                  </button>
                </Card>
                <Card>
                  <span className="eyebrow">PRÓXIMO FOCO</span>
                  <h2>Vale uma nova leitura</h2>
                  {state.recommendations.length ? (
                    state.recommendations.map((c) => (
                      <div className="recommendation" key={c.id}>
                        <strong>{c.name}</strong>
                        <p>{c.reason}</p>
                        {c.recent_errors?.map((error, index) => (
                          <button
                            className="text-button"
                            key={index}
                            onClick={() =>
                              void run(() => loadExam(error.assessment_id))
                            }
                          >
                            Rever erro: {error.stem}
                          </button>
                        ))}
                        {c.notes.slice(0, 2).map((n) => (
                          <button
                            className="text-button"
                            key={n.id}
                            onClick={() => void viewNote(n.id)}
                          >
                            ▱ {n.title}
                          </button>
                        ))}
                      </div>
                    ))
                  ) : (
                    <p className="muted">
                      Faça uma avaliação diagnóstica para descobrir seus
                      próximos focos. Sem tentativas, o domínio é desconhecido.
                    </p>
                  )}
                </Card>
                {state.evaluated_notes.length > 0 && (
                  <Card>
                    <span className="eyebrow">ÚLTIMAS NOTAS AVALIADAS</span>
                    {state.evaluated_notes.map((n) => (
                      <button
                        key={n.id}
                        className="text-button"
                        onClick={() => void viewNote(n.id)}
                      >
                        ▱ {n.title}
                      </button>
                    ))}
                  </Card>
                )}
                <p className="aside-note">
                  ◈ As notas são suas fontes. A IA propõe questões. Suas
                  respostas fornecem evidências de aprendizado.
                </p>
              </div>
            </div>
          )}
          {page === "exam" &&
            (!exam ? (
              <Card>
                <Empty>
                  {state.today_exam
                    ? "Sua prova está salva e disponível."
                    : "Ainda não há prova aberta. Gere a avaliação diária quando suas fontes e o provedor estiverem configurados."}
                </Empty>
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => void daily()}
                >
                  Abrir prova de hoje
                </button>
              </Card>
            ) : (
              <div className="exam-layout">
                <div>
                  {finished && (
                    <Card className="result">
                      <span className="eyebrow">
                        RESULTADO OBSERVADO · {dateLabel(exam.for_date)}
                      </span>
                      <strong>
                        {exam.score}
                        <small>/100</small>
                      </strong>
                      <h2>Um retrato deste momento.</h2>
                      <p>
                        {exam.items.filter((i) => i.is_correct).length} acertos
                        em {exam.items.length} questões. Revise as explicações e
                        as notas de origem.
                      </p>
                    </Card>
                  )}
                  {current && (
                    <Card className="question">
                      <div className="section-heading">
                        <span className="eyebrow">
                          QUESTÃO {position + 1} DE {exam.items.length}
                        </span>
                        <span className="badge">
                          {
                            {
                              introductory: "Introdutória",
                              intermediate: "Intermediária",
                              advanced: "Avançada",
                            }[current.difficulty]
                          }
                        </span>
                      </div>
                      <progress
                        aria-label="Questões respondidas"
                        value={
                          exam.items.filter((i) => i.selected.length).length
                        }
                        max={exam.items.length}
                      />
                      <h2>{current.stem}</h2>
                      <fieldset disabled={finished || saving || busy}>
                        <legend className="sr-only">
                          Selecione uma alternativa
                        </legend>
                        {current.options.map((o) => (
                          <label
                            key={o.option_key}
                            className={`option ${current.selected.includes(o.option_key) ? "selected" : ""} ${finished && o.is_correct ? "correct" : ""}`}
                          >
                            <input
                              type="radio"
                              name={`question-${current.id}`}
                              checked={current.selected.includes(o.option_key)}
                              onChange={() => void choose(o.option_key)}
                            />
                            <span className="option-letter">
                              {o.option_key}
                            </span>
                            <span>{o.body}</span>
                            {finished && o.is_correct === 1 && (
                              <strong>✓ Gabarito</strong>
                            )}
                          </label>
                        ))}
                      </fieldset>
                      <p className="save-status" role="status">
                        {saving
                          ? "Salvando resposta…"
                          : finished
                            ? current.is_correct
                              ? "✓ Resposta correta"
                              : current.selected.length
                                ? "↻ Reveja este conceito"
                                : "— Não respondida"
                            : current.selected.length
                              ? "✓ Resposta salva neste computador"
                              : "Selecione uma alternativa"}
                      </p>
                      {finished && (
                        <div className="explanation">
                          <span className="eyebrow">
                            EXPLICAÇÃO GERADA POR IA
                          </span>
                          <p>{current.explanation}</p>
                          <span className="muted">
                            Confira as fontes. A correção compara sua escolha
                            com o gabarito persistido.
                          </span>
                          {current.validation_status === "flagged" ? (
                            <p className="warning">
                              ⚑ Questão sinalizada; excluída da estimativa de
                              domínio.
                            </p>
                          ) : (
                            <button
                              className="text-button"
                              onClick={() => setReport(current.question_id)}
                            >
                              ⚑ Sinalizar erro ou ambiguidade
                            </button>
                          )}
                        </div>
                      )}
                      <div className="question-actions">
                        <button
                          disabled={position === 0 || saving}
                          onClick={() => setPosition(position - 1)}
                        >
                          ← Anterior
                        </button>
                        {position < exam.items.length - 1 ? (
                          <button
                            onClick={() => setPosition(position + 1)}
                            disabled={saving}
                          >
                            Próxima →
                          </button>
                        ) : (
                          !finished && (
                            <button
                              className="primary"
                              disabled={busy || saving}
                              onClick={() => setConfirm(true)}
                            >
                              Finalizar prova
                            </button>
                          )
                        )}
                      </div>
                    </Card>
                  )}
                </div>
                <div>
                  <Card>
                    <h2>Sua avaliação</h2>
                    {exam.coverage_warning && (
                      <p className="warning">{exam.coverage_warning}</p>
                    )}
                    <p>
                      {exam.goal_title} · {dateLabel(exam.for_date)}
                    </p>
                    <div className="question-map">
                      {exam.items.map((i, index) => (
                        <button
                          key={i.id}
                          disabled={saving}
                          aria-label={`Questão ${index + 1}${i.selected.length ? ", respondida" : ""}`}
                          aria-current={position === index ? "step" : undefined}
                          className={`${i.selected.length ? "answered" : ""} ${position === index ? "current" : ""}`}
                          onClick={() => setPosition(index)}
                        >
                          {index + 1}
                        </button>
                      ))}
                    </div>
                    <p className="muted">
                      {exam.items.filter((i) => i.selected.length).length} de{" "}
                      {exam.items.length} respondidas
                    </p>
                  </Card>
                  {current && (
                    <Card>
                      <span className="eyebrow">
                        {finished ? "FONTES E CONCEITOS" : "MODO AVALIAÇÃO"}
                      </span>
                      {finished ? (
                        <>
                          <h2>Volte à origem</h2>
                          {current.sources.map((n) => (
                            <div key={n.id}>
                              <button
                                className="text-button"
                                onClick={() => void viewNote(n.id)}
                              >
                                ▱ {n.title}
                              </button>
                              {(n.changed === 1 || n.missing_at) && (
                                <p className="warning">
                                  Fonte {n.missing_at ? "removida" : "alterada"}{" "}
                                  desde a geração.
                                </p>
                              )}
                            </div>
                          ))}
                          <div className="tags">
                            {current.concepts.map((c) => (
                              <span className="badge" key={c.id}>
                                {c.name}
                              </span>
                            ))}
                          </div>
                        </>
                      ) : (
                        <p className="muted">
                          Gabarito, explicações e notas ficam disponíveis após
                          finalizar. Você pode sair e retomar depois.
                        </p>
                      )}
                    </Card>
                  )}
                </div>
              </div>
            ))}
          {page === "history" && (
            <Card>
              {state.history.length ? (
                <HistoryList
                  history={state.history}
                  onOpen={(id) => void run(() => loadExam(id))}
                />
              ) : (
                <Empty>
                  Você ainda não tem provas. Sua trajetória aparecerá aqui.
                </Empty>
              )}
            </Card>
          )}
          {page === "knowledge" && (
            <>
              <p className="notice">
                Os títulos e subtítulos das notas sugerem conceitos. Desmarque
                os que não pertencem ao objetivo. Domínio é uma estimativa;
                confiança = evidências ÷ (evidências + 10).
              </p>
              <div className="concept-grid">
                {state.concepts.map((c) => (
                  <Card key={c.id}>
                    <div className="section-heading">
                      <span className="concept-icon">◇</span>
                      <label>
                        <input
                          aria-label={`Incluir ${c.name} nas avaliações`}
                          type="checkbox"
                          checked={!!c.enabled}
                          disabled={busy}
                          onChange={() =>
                            void run(async () => {
                              await api(`/concepts/${c.id}`, "PUT", {
                                enabled: !c.enabled,
                              });
                              await refresh();
                            })
                          }
                        />{" "}
                        Incluir
                      </label>
                    </div>
                    <h2>{c.name}</h2>
                    <div className="mastery">
                      <span>Domínio estimado</span>
                      <strong>{pct(c.score)}</strong>
                    </div>
                    {c.score !== null && (
                      <progress
                        aria-label={`Domínio estimado de ${c.name}`}
                        value={c.score}
                        max={1}
                      />
                    )}
                    <p className="muted">
                      {c.evidence_count} evidências ·{" "}
                      {Math.round(c.confidence * 100)}% de confiança
                    </p>
                    {c.notes.slice(0, 3).map((n) => (
                      <button
                        className="note-link"
                        key={n.id}
                        onClick={() => void viewNote(n.id)}
                      >
                        ▱ {n.title}
                      </button>
                    ))}
                  </Card>
                ))}
              </div>
              {!state.concepts.length && (
                <Card>
                  <Empty>
                    Cadastre um objetivo e indexe suas notas para revisar os
                    primeiros conceitos.
                  </Empty>
                </Card>
              )}
            </>
          )}
          {page === "notes" && (
            <>
              <SourceForm
                sources={state.sources}
                busy={busy}
                onSave={(data) =>
                  run(async () => {
                    const result = await api("/sources", "POST", data);
                    await refresh();
                    setMessage(
                      `${result.indexed} notas indexadas. ${(result.warnings || []).join("; ")}`,
                    );
                  })
                }
                onIndex={(id) =>
                  run(async () => {
                    const result = await api(`/sources/${id}/index`, "POST");
                    await refresh();
                    setMessage(
                      `${result.changed} notas atualizadas. ${(result.warnings || []).join("; ")}`,
                    );
                  })
                }
              />
              <Card>
                <h2>
                  Biblioteca local{" "}
                  <span className="muted">· {state.notes.length} notas</span>
                </h2>
                {state.notes.length ? (
                  <div className="notes-list">
                    {state.notes.map((n) => (
                      <button key={n.id} onClick={() => void viewNote(n.id)}>
                        <span className="note-symbol">▱</span>
                        <span>
                          <strong>{n.title}</strong>
                          <small>
                            {n.source_name} / {n.relative_path}
                          </small>
                        </span>
                        <span className="badge">
                          {n.missing_at
                            ? "Indisponível"
                            : !n.source_enabled
                              ? "Fonte desativada"
                              : "Markdown"}
                        </span>
                      </button>
                    ))}
                  </div>
                ) : (
                  <Empty>
                    Autorize uma pasta Markdown acima. Nenhum arquivo será
                    alterado.
                  </Empty>
                )}
              </Card>
            </>
          )}
          {page === "settings" && (
            <div className="settings-grid">
              <div>
                <Card>
                  <span className="eyebrow">01 · DIREÇÃO</span>
                  <h2>
                    {state.goal
                      ? "Novo objetivo de estudo"
                      : "O que você quer aprender?"}
                  </h2>
                  {state.goal && (
                    <p className="muted">
                      Atual: {state.goal.title}. Criar outro pausa o atual e
                      preserva o histórico.
                    </p>
                  )}
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      void run(async () => {
                        await api("/goals", "POST", {
                          title: f.get("title"),
                          description: f.get("description"),
                        });
                        await refresh();
                        setMessage(
                          "Objetivo criado. Revise os conceitos em Conhecimento.",
                        );
                      });
                    }}
                  >
                    <Field label="Título do objetivo">
                      <input
                        name="title"
                        required
                        maxLength={160}
                        placeholder="Ex.: compreender redes de computadores"
                      />
                    </Field>
                    <Field label="O que você quer conseguir fazer?">
                      <textarea
                        name="description"
                        rows={3}
                        maxLength={3000}
                        placeholder="Descreva seu foco e o que pretende dominar."
                      />
                    </Field>
                    <button className="primary" disabled={busy}>
                      Salvar objetivo
                    </button>
                  </form>
                </Card>
                <SourceForm
                  sources={state.sources}
                  busy={busy}
                  onSave={(data) =>
                    run(async () => {
                      const result = await api("/sources", "POST", data);
                      await refresh();
                      setMessage(
                        `${result.indexed} notas indexadas. ${(result.warnings || []).join("; ")}`,
                      );
                    })
                  }
                  onIndex={(id) =>
                    run(async () => {
                      await api(`/sources/${id}/index`, "POST");
                      await refresh();
                      setMessage("Fonte reindexada.");
                    })
                  }
                />
              </div>
              <div>
                <ProviderForm
                  provider={state.provider}
                  busy={busy}
                  onSave={(data) =>
                    run(async () => {
                      await api("/provider", "PUT", data);
                      await refresh();
                      setMessage("Configurações de IA salvas.");
                    })
                  }
                />
                <Card>
                  <span className="eyebrow">04 · SEUS DADOS</span>
                  <h2>Uma cópia para guardar</h2>
                  <p className="muted">
                    Exporte uma cópia consistente do banco. Ela inclui
                    avaliações, respostas e metadados, sem a chave da API e sem
                    copiar suas notas.
                  </p>
                  <button
                    disabled={busy}
                    onClick={() =>
                      void run(async () => {
                        await api("/backup", "POST");
                        setMessage(
                          "Backup criado na pasta local de dados e disponibilizado para download.",
                        );
                      })
                    }
                  >
                    Exportar banco SQLite ↓
                  </button>
                  <p className="muted">
                    Para restaurar, encerre o aplicativo e substitua o banco
                    conforme o README.
                  </p>
                </Card>
              </div>
            </div>
          )}
        </main>
        <footer>
          ObsIA <span>Notas → conceitos → avaliação → próximo estudo</span>
          <span>Local-first · v0.1.0</span>
        </footer>
      </div>
      {confirm && (
        <Modal
          title="Finalizar esta avaliação?"
          close={() => setConfirm(false)}
        >
          <p>
            {exam!.items.filter((i) => !i.selected.length).length} questões sem
            resposta. Elas contarão como erro. Depois de finalizar, as respostas
            ficam bloqueadas.
          </p>
          <button
            className="primary"
            disabled={busy}
            onClick={() => void finish()}
          >
            Confirmar e ver resultado
          </button>
        </Modal>
      )}
      {preview && (
        <Modal title={preview.title} close={() => setPreview(null)}>
          <pre className="markdown-preview">{preview.content}</pre>
          <button
            disabled={busy}
            onClick={() =>
              void run(async () => {
                await api(`/notes/${preview.id}/open`, "POST");
              })
            }
          >
            Abrir no editor padrão ↗
          </button>
        </Modal>
      )}
      {report !== null && (
        <Modal title="Sinalizar uma questão" close={() => setReport(null)}>
          <p>
            A questão será marcada para revisão e deixará de contar na
            estimativa de domínio. A pontuação histórica é preservada.
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const reason = new FormData(e.currentTarget).get("reason");
              void run(async () => {
                await api(`/questions/${report}/report`, "POST", { reason });
                setReport(null);
                if (exam) setExam(await api(`/assessments/${exam.id}`));
                await refresh();
                setMessage(
                  "Questão sinalizada. Obrigado por revisar o material.",
                );
              });
            }}
          >
            <Field label="O que parece errado ou ambíguo?">
              <textarea name="reason" required minLength={5} maxLength={2000} />
            </Field>
            <button disabled={busy} className="primary">
              Registrar sinalização
            </button>
          </form>
        </Modal>
      )}
    </div>
  );
}

function HistoryList({
  history,
  onOpen,
}: {
  history: State["history"];
  onOpen: (id: number) => void;
}) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Data</th>
            <th>Objetivo</th>
            <th>Status</th>
            <th>Resultado</th>
            <th>
              <span className="sr-only">Abrir</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {history.map((h) => (
            <tr key={h.id}>
              <td>{dateLabel(h.for_date)}</td>
              <td>{h.goal_title}</td>
              <td>
                <span
                  className={`badge ${h.status === "finished" ? "green" : ""}`}
                >
                  {status(h.status)}
                </span>
              </td>
              <td>{h.score === null ? "—" : `${h.score}%`}</td>
              <td>
                <button
                  aria-label={`Abrir prova de ${h.for_date}`}
                  onClick={() => onOpen(h.id)}
                >
                  ↗
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Heatmap({ state }: { state: State }) {
  const end = new Date(state.today + "T12:00:00");
  const start = new Date(end);
  start.setDate(start.getDate() - 181 - start.getDay());
  const days = [];
  for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
    const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const activity = state.activity.find((a) => a.day === key);
    days.push({ key, activity });
  }
  return (
    <>
      <div className="heatmap-scroll">
        <div className="heatmap">
          {days.map(({ key, activity }) => (
            <span
              tabIndex={0}
              key={key}
              className={`cell level-${activity ? Math.min(4, Math.ceil(activity.questions / 3)) : 0}`}
              title={`${key}: ${activity?.questions || 0} questões respondidas, ${activity?.exams || 0} provas concluídas`}
              aria-label={`${key}: ${activity?.questions || 0} questões respondidas, ${activity?.exams || 0} provas concluídas`}
            />
          ))}
        </div>
      </div>
      <div className="heatmap-legend">
        <span>Atividade de avaliações concluídas</span>
        <span>
          Menos{" "}
          {[0, 1, 2, 3, 4].map((i) => (
            <i key={i} className={`cell level-${i}`} />
          ))}{" "}
          Mais
        </span>
      </div>
    </>
  );
}
function SourceForm({
  sources,
  busy,
  onSave,
  onIndex,
}: {
  sources: Source[];
  busy: boolean;
  onSave: (data: unknown) => Promise<void>;
  onIndex: (id: number) => Promise<void>;
}) {
  const [path, setPath] = useState(""),
    [name, setName] = useState(""),
    [include, setInclude] = useState(""),
    [exclude, setExclude] = useState(""),
    [enabled, setEnabled] = useState(true),
    [error, setError] = useState("");
  function edit(s: Source) {
    setPath(s.root_path);
    setName(s.name);
    setInclude(JSON.parse(s.include_paths).join("\n"));
    setExclude(JSON.parse(s.exclude_paths).join("\n"));
    setEnabled(!!s.enabled);
  }
  return (
    <Card>
      <span className="eyebrow">02 · FONTES AUTORIZADAS</span>
      <h2>Suas notas, o ponto de partida</h2>
      {sources.map((s) => (
        <div className="source-row" key={s.id}>
          <span>
            <strong>{s.name}</strong>
            <small>
              {s.enabled ? "Ativa" : "Desativada"} · {s.root_path}
            </small>
          </span>
          <button disabled={busy} onClick={() => edit(s)}>
            Editar
          </button>
          <button
            disabled={busy || !s.enabled}
            onClick={() => void onIndex(s.id)}
          >
            Reindexar
          </button>
        </div>
      ))}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void onSave({
            name,
            root_path: path,
            enabled,
            include_paths: include
              .split("\n")
              .map((s) => s.trim())
              .filter(Boolean),
            exclude_paths: exclude
              .split("\n")
              .map((s) => s.trim())
              .filter(Boolean),
          });
        }}
      >
        <Field label="Nome da fonte">
          <input
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Meu vault de estudos"
          />
        </Field>
        <Field label="Pasta local autorizada">
          <div className="input-action">
            <input
              required
              value={path}
              onChange={(e) => setPath(e.target.value)}
              placeholder="/home/voce/Notas"
            />
            {native && (
              <button
                type="button"
                onClick={async () => {
                  try {
                    const selected = await open({
                      directory: true,
                      multiple: false,
                    });
                    if (selected) setPath(selected);
                  } catch (e) {
                    setError(String(e));
                  }
                }}
              >
                Escolher
              </button>
            )}
          </div>
        </Field>
        <details>
          <summary>Filtros de leitura</summary>
          <p className="muted">
            Um caminho relativo por linha. Diretórios ocultos e links simbólicos
            são sempre ignorados.
          </p>
          <Field label="Incluir apenas estas subpastas (vazio = todas)">
            <textarea
              rows={2}
              value={include}
              onChange={(e) => setInclude(e.target.value)}
            />
          </Field>
          <Field label="Excluir do índice e do envio à IA">
            <textarea
              rows={2}
              value={exclude}
              onChange={(e) => setExclude(e.target.value)}
              placeholder="Pessoal\nDiário"
            />
          </Field>
        </details>
        <label className="check">
          <input
            type="checkbox"
            checked={enabled}
            onChange={(e) => setEnabled(e.target.checked)}
          />{" "}
          Habilitar esta fonte
        </label>
        <button disabled={busy} className="primary">
          Autorizar e salvar fonte
        </button>
        {error && <p role="alert">{error}</p>}
      </form>
    </Card>
  );
}
function ProviderForm({
  provider,
  busy,
  onSave,
}: {
  provider: Partial<Provider>;
  busy: boolean;
  onSave: (value: unknown) => Promise<void>;
}) {
  const [config, setConfig] = useState<Provider>({
    base_url: "",
    model: "",
    retention_url: "",
    consent: false,
    max_attempts: 2,
    ...provider,
  });
  const [secret, setSecret] = useState("");
  useEffect(
    () => setConfig((c) => ({ ...c, ...provider })),
    [JSON.stringify(provider)],
  );
  function change(key: keyof Provider, value: string | boolean | number) {
    setConfig((c) => ({ ...c, [key]: value }));
  }
  return (
    <Card>
      <span className="eyebrow">03 · INTELIGÊNCIA SOB SEU CONTROLE</span>
      <h2>Provedor de IA</h2>
      <p className="muted">
        API compatível com Chat Completions e saída JSON. Até 16 trechos de
        2.500 caracteres por geração, além de conceitos e objetivo. Cada
        tentativa usa geração e revisão; pode haver cobrança pelo provedor.
      </p>
      <form
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          const api_key = secret;
          setSecret("");
          void onSave({ ...config, api_key });
        }}
      >
        <Field label="URL base HTTPS">
          <input
            type="url"
            required
            value={config.base_url}
            onChange={(e) => change("base_url", e.target.value)}
            placeholder="https://seu-provedor.example/v1"
          />
        </Field>
        <Field label="Modelo">
          <input
            required
            value={config.model}
            onChange={(e) => change("model", e.target.value)}
            placeholder="Identificador do modelo"
          />
        </Field>
        <Field label="Chave da API (em branco mantém a salva)">
          <input
            type="password"
            autoComplete="new-password"
            value={secret}
            onChange={(e) => setSecret(e.target.value)}
          />
        </Field>
        <Field label="Link HTTPS da política de retenção do provedor">
          <input
            type="url"
            value={config.retention_url}
            onChange={(e) => change("retention_url", e.target.value)}
          />
        </Field>
        <Field label="Limite de tentativas por prova">
          <select
            value={config.max_attempts}
            onChange={(e) => change("max_attempts", Number(e.target.value))}
          >
            <option value={1}>1 tentativa</option>
            <option value={2}>2 tentativas</option>
            <option value={3}>3 tentativas</option>
          </select>
        </Field>
        <p className="notice">
          A retenção e o uso dos dados seguem a política do provedor
          selecionado. O ObsIA não garante retenção zero. Leia a política antes
          de autorizar o envio.
        </p>
        {config.retention_url && (
          <p className="muted">Política informada: {config.retention_url}</p>
        )}
        <label className="check">
          <input
            type="checkbox"
            checked={config.consent}
            onChange={(e) => change("consent", e.target.checked)}
          />
          <span>
            Autorizo transmitir trechos das fontes habilitadas, conceitos e
            objetivo para geração e revisão por este provedor.
          </span>
        </label>
        <button disabled={busy} className="primary">
          Salvar configuração
        </button>
      </form>
    </Card>
  );
}
function Modal({
  title,
  children,
  close,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
    return () => ref.current?.close();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      aria-label={title}
    >
      <div className="section-heading">
        <h2>{title}</h2>
        <button aria-label="Fechar" onClick={close}>
          ×
        </button>
      </div>
      {children}
    </dialog>
  );
}
