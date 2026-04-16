export type MetricTone = "positive" | "neutral" | "attention";

export interface MetricCardData {
  label: string;
  value: string;
  delta: string;
  helper: string;
  tone: MetricTone;
}

export interface FunnelStage {
  stage: string;
  count: number;
  conversion: number;
}

export interface CampaignPerformance {
  name: string;
  channel: string;
  contacts: number;
  openRate: number;
  replyRate: number;
  meetingRate: number;
}

export interface CityCoverage {
  city: string;
  targetDistributors: number;
  engagedDistributors: number;
  meetings: number;
}

export interface BreakdownItem {
  label: string;
  value: number;
}

export interface ActionItem {
  title: string;
  owner: string;
  deadline: string;
  reason: string;
  priority: "High" | "Medium" | "Low";
}

export interface MeetingSummary {
  title: string;
  account: string;
  summary: string;
  nextStep: string;
  urgency: string;
  buyingSignal: boolean;
}

export interface SignalInsight {
  title: string;
  account: string;
  signalType: string;
  sentiment: string;
  evidence: string;
  recommendation: string;
}

export interface DashboardSnapshot {
  sourceMode: string;
  lastUpdated: string;
  metrics: MetricCardData[];
  funnel: FunnelStage[];
  campaigns: CampaignPerformance[];
  cityCoverage: CityCoverage[];
  intents: BreakdownItem[];
  sentiments: BreakdownItem[];
  objections: string[];
  distributorNeeds: string[];
  actionQueue: ActionItem[];
  meetings: MeetingSummary[];
  signalInsights: SignalInsight[];
}

export interface UploadBatch {
  id: number;
  filename: string;
  document_type: string | null;
  source: string | null;
  status: string;
  stored_path: string;
  processed_path: string | null;
  rows_ingested: number;
  notes: string | null;
  created_at: string;
  processed_at: string | null;
}
