export type Role = 'admin' | 'learner';

export interface User {
  id: number;
  username: string;
  full_name: string;
  role: Role;
  language: 'zh' | 'en';
}

export interface DocumentItem {
  id: number;
  file_name: string;
  file_type: string;
  file_size: number;
  ingest_status: string;
  version: number;
  ingest_error?: string | null;
  ingest_cancel_requested?: boolean;
  is_deleted?: boolean;
  deleted_at?: string | null;
  deleted_by?: number | null;
  created_at: string;
}

export interface ChunkCitation {
  chunk_id: number;
  document_id: number;
  file_name: string;
  source_page?: number | null;
  title?: string | null;
  chunk_type?: string | null;
  language?: string | null;
  symbol_name?: string | null;
  symbol_kind?: string | null;
  start_line?: number | null;
  end_line?: number | null;
}

export interface ChatTurn {
  role: 'user' | 'assistant';
  content: string;
  citations?: ChunkCitation[];
}

export interface ChatSession {
  id: number;
  title: string;
  created_at: string;
  last_message_preview: string;
  message_count: number;
}

export interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  citations: ChunkCitation[];
  created_at: string;
}

export interface ChatSceneTemplate {
  id: 'general' | 'code_style' | 'git_flow' | 'security' | 'architecture';
  labelKey: string;
  promptPrefix: string;
}

export interface ChatComposerState {
  selectedTemplateId: ChatSceneTemplate['id'];
  draft: string;
  isSending: boolean;
}

export interface LearningTask {
  id?: number;
  phase_index: number;
  task_type: string;
  title: string;
  detail: string;
  order_index: number;
  task_metadata?: Record<string, any>;
}

export interface LearningPlan {
  id: number;
  name: string;
  description: string;
  language: string;
  status: string;
  generation_mode?: 'manual' | 'template' | 'ai_doc_driven';
  review_status?: 'pending_review' | 'approved' | 'rejected';
  quality_report?: Record<string, any>;
  created_at: string;
  tasks: LearningTask[];
}

export interface EmployeeProfile {
  role: string;
  level: string;
  department: string;
}

export interface DocumentScope {
  document_ids?: number[];
  tags?: string[];
}

export interface PlanMeta {
  coverage_ratio: number;
  confidence: number;
  key_domains: string[];
  risks: string[];
  summary: string;
}

export interface GeneratedPlanFromDocuments {
  plan: LearningPlan;
  plan_meta: PlanMeta;
}

export interface PlanEvidenceCitation {
  chunk_id: number;
  document_id: number;
  file_name: string;
  title?: string | null;
  source_page?: number | null;
  snippet?: string | null;
}

export interface PlanEvidenceItem {
  task_id: number;
  task_title: string;
  citations: PlanEvidenceCitation[];
}

export interface PlanEvidenceResponse {
  plan_id: number;
  items: PlanEvidenceItem[];
}

export interface Assessment {
  id: number;
  title: string;
  questions: Array<{ id: string; question: string }>;
}

export interface ProgressSnapshot {
  total_events: number;
  completed_tasks: number;
  avg_assessment_score: number;
}

export type ChatResponseStreamEvent =
  | { type: 'meta'; session_id: number }
  | { type: 'token'; content: string }
  | { type: 'citation'; citations: ChunkCitation[] }
  | { type: 'suggestion'; content: string }
  | { type: 'done' }
  | { type: 'error'; content: string };
