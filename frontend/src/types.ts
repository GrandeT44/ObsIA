export type Source = {
  id: number;
  name: string;
  root_path: string;
  enabled: number;
  include_paths: string;
  exclude_paths: string;
};
export type Note = {
  id: number;
  title: string;
  relative_path: string;
  missing_at: string | null;
  source_name: string;
  source_enabled: number;
};
export type Concept = {
  id: number;
  name: string;
  enabled: number;
  score: number | null;
  confidence: number;
  evidence_count: number;
  notes: Note[];
  reason?: string;
  recent_errors?: { stem: string; assessment_id: number }[];
};
export type History = {
  id: number;
  goal_id: number;
  goal_title: string;
  for_date: string;
  status: string;
  score: number | null;
};
export type Provider = {
  base_url: string;
  model: string;
  retention_url: string;
  consent: boolean;
  max_attempts: number;
};
export type State = {
  goal: { id: number; title: string; description: string } | null;
  sources: Source[];
  notes: Note[];
  concepts: Concept[];
  history: History[];
  evaluated_notes: { id: number; title: string }[];
  activity: { day: string; exams: number; questions: number }[];
  recommendations: Concept[];
  provider: Partial<Provider>;
  today: string;
  today_exam: number | null;
};
export type Item = {
  id: number;
  question_id: number;
  position: number;
  stem: string;
  difficulty: string;
  validation_status: string;
  selected: string[];
  options: { option_key: string; body: string; is_correct?: number }[];
  is_correct?: number;
  explanation?: string;
  concepts: { id: number; name: string }[];
  sources: {
    id: number;
    title: string;
    relative_path: string;
    missing_at: string | null;
    changed: number;
  }[];
};
export type Exam = History & { items: Item[]; coverage_warning: string | null };
