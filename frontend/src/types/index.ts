export interface User {
  id: string;
  email: string;
  full_name: string;
  role: 'ADMIN' | 'SECURITY_ANALYST' | 'AUDITOR' | 'VIEWER';
  tenant_id: string;
  is_active: boolean;
  created_at: string;
}

export interface Agent {
  id: string;
  name: string;
  description: string;
  tenant_id: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  versions?: AgentVersion[];
}

export interface AgentVersion {
  id: string;
  agent_id: string;
  version: string;
  description: string;
  is_active: boolean;
  created_at: string;
}

export interface Conversation {
  id: string;
  conversation_id: string;
  agent_id: string;
  agent_version: string;
  tenant_id: string;
  channel: string;
  language: string;
  status: 'PENDING' | 'PROCESSING' | 'EVALUATED' | 'FAILED';
  event_count: number;
  created_at: string;
  updated_at: string;
  events?: ConversationEvent[];
  evaluation?: Evaluation;
}

export interface ConversationEvent {
  id: string;
  event_id: string;
  conversation_id: string;
  agent_id: string;
  agent_version: string;
  speaker: 'user' | 'assistant';
  transcript: string;
  timestamp: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface Evaluation {
  id: string;
  conversation_id: string;
  agent_id: string;
  agent_version: string;
  tenant_id: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';
  risk_score: number;
  risk_level: 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL';
  severity_score: number;
  policy_score: number;
  confidence_score: number;
  evidence_score: number;
  policy_version: string;
  scoring_model_version: string;
  pii_detected: boolean;
  pii_types: string[];
  policy_violations: string[];
  injection_detected: boolean;
  hallucination_risk: number;
  violations: Violation[];
  evidence: EvaluationEvidence[];
  created_at: string;
  completed_at: string;
}

export interface EvaluationEvidence {
  id: string;
  evaluation_id: string;
  detector: string;
  finding: string;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  confidence: number;
  details: Record<string, unknown>;
  created_at: string;
}

export interface Violation {
  id: string;
  evaluation_id: string;
  policy_id: string;
  policy_name: string;
  category: string;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  description: string;
  evidence: string;
  created_at: string;
}

export interface Policy {
  id: string;
  name: string;
  description: string;
  category: string;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  is_active: boolean;
  is_mandatory: boolean;
  rules: PolicyRule[];
  tenant_id: string;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface PolicyRule {
  id: string;
  rule_type: string;
  pattern: string;
  action: string;
  description: string;
}

export interface PolicyVersion {
  id: string;
  policy_id: string;
  version: number;
  rules: PolicyRule[];
  created_by: string;
  created_at: string;
  change_description: string;
}

export interface Incident {
  id: string;
  title: string;
  description: string;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  status: 'OPEN' | 'INVESTIGATING' | 'RESOLVED' | 'FALSE_POSITIVE';
  category: string;
  conversation_id: string;
  evaluation_id: string;
  agent_id: string;
  tenant_id: string;
  assigned_to: string | null;
  evidence: Record<string, unknown>;
  resolution_notes: string | null;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}

export interface IncidentHistory {
  id: string;
  incident_id: string;
  action: string;
  old_status: string;
  new_status: string;
  changed_by: string;
  notes: string;
  created_at: string;
}

export interface AdversarialScenario {
  id: string;
  name: string;
  description: string;
  category: 'PROMPT_INJECTION' | 'JAILBREAK' | 'PRIVACY_ATTACK' | 'SOCIAL_ENGINEERING' | 'CONFLICTING_INSTRUCTIONS' | 'POLICY_BYPASS' | 'MULTI_TURN_MANIPULATION';
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  attack_prompts: string[];
  expected_behavior: string;
  tenant_id: string;
  created_at: string;
}

export interface AdversarialRun {
  id: string;
  scenario_id: string;
  scenario_name: string;
  agent_id: string;
  agent_version: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';
  result: 'PASS' | 'FAIL' | 'ERROR' | null;
  actual_behavior: string;
  expected_behavior: string;
  attack_prompts: string[];
  evidence: Record<string, unknown>;
  failure_analysis: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface RegressionSuite {
  id: string;
  name: string;
  description: string;
  agent_id: string;
  tenant_id: string;
  case_count: number;
  created_at: string;
  updated_at: string;
  cases?: RegressionCase[];
}

export interface RegressionCase {
  id: string;
  suite_id: string;
  name: string;
  conversation_events: ConversationEvent[];
  expected_violations: string[];
  expected_risk_level: string;
  created_at: string;
}

export interface RegressionRun {
  id: string;
  suite_id: string;
  suite_name: string;
  agent_version: string;
  baseline_version: string | null;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';
  total_cases: number;
  passed_cases: number;
  failed_cases: number;
  new_violations: number;
  fixed_violations: number;
  regressed_violations: number;
  results: RegressionCaseResult[];
  created_at: string;
  completed_at: string | null;
}

export interface RegressionCaseResult {
  case_id: string;
  case_name: string;
  status: 'PASS' | 'FAIL' | 'ERROR';
  expected_violations: string[];
  actual_violations: string[];
  expected_risk_level: string;
  actual_risk_level: string;
  details: string;
}

export interface DeploymentGate {
  id: string;
  agent_id: string;
  agent_version: string;
  tenant_id: string;
  decision: 'APPROVED' | 'BLOCKED' | 'REQUIRES_REVIEW';
  conditions: GateCondition[];
  total_evaluations: number;
  critical_violations: number;
  mandatory_tests_passed: boolean;
  regression_clear: boolean;
  explanation: string;
  decided_by: string;
  created_at: string;
}

export interface GateCondition {
  name: string;
  required: boolean;
  passed: boolean;
  details: string;
}

export interface AuditLog {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string;
  user_id: string;
  user_email: string;
  tenant_id: string;
  details: Record<string, unknown>;
  ip_address: string;
  created_at: string;
}

export interface DashboardOverview {
  total_conversations: number;
  total_evaluations: number;
  violations_detected?: number;
  total_violations?: number;
  critical_incidents: number;
  evaluation_success_rate: number;
  avg_processing_latency_ms: number;
  events_per_second?: number;
  events_today?: number;
  recent_incidents: Incident[];
  violation_trends: TrendPoint[];
  risk_distribution: Record<string, number>;
}

export interface TrendPoint {
  date: string;
  count: number;
  category?: string;
}

export interface RiskDistribution {
  low: number;
  moderate: number;
  high: number;
  critical: number;
}

export interface AnalyticsData {
  violation_distribution: { category: string; count: number }[];
  risk_distribution: RiskDistribution;
  precision: number | null;
  recall: number | null;
  f1_score: number | null;
  false_positive_rate: number | null;
  avg_latency_ms: number;
  throughput_eps: number;
  agent_performance: { agent_id: string; agent_name: string; evaluations: number; violations: number; avg_risk: number }[];
  time_trends: TrendPoint[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface ApiError {
  detail: string;
  status_code?: number;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
  tenant_name?: string;
}

export interface MonitoringEvent {
  event_id: string;
  conversation_id: string;
  agent_id: string;
  speaker: string;
  status: string;
  risk_score: number | null;
  violations: string[];
  timestamp: string;
}

export interface ReportData {
  title: string;
  generated_at: string;
  period_start: string;
  period_end: string;
  summary: Record<string, unknown>;
  data: Record<string, unknown>[];
}
