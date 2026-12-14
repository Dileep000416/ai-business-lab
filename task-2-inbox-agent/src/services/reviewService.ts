
import fs from "node:fs";
import path from "node:path";
import type { IncomingEmail } from "./inboxProcessor";

const DATA_DIR = path.join(process.cwd(), "src", "data");
const STORAGE_FILE = path.join(DATA_DIR, "reviewQueue.json");
const AUTONOMY_FILE = path.join(DATA_DIR, "autonomyStats.json");

const AUTONOMY_THRESHOLD = 20;

type ReviewAction = "approved" | "rejected" | "escalated";

interface DraftVersion {
  version: number;
  content: string;
  timestamp: string;
}

interface ReviewerFeedback {
  feedback: string;
  timestamp: string;
}

interface AutonomyStat {
  category: string;
  consecutiveUnchangedApprovals: number;
  eligible: boolean;
  updatedAt: string;
}

export interface ReviewRecord {
  id: string;
  email: IncomingEmail;
  result: Record<string, any>;
  reviewStatus: "pending" | "approved" | "rejected" | "escalated";
  reviewerNote: string | null;
  draftVersions: DraftVersion[];
  feedbackHistory: ReviewerFeedback[];
  audit: Array<{
    action: string;
    note: string | null;
    timestamp: string;
    unchangedDraft?: boolean;
  }>;
}

function readRecords(): ReviewRecord[] {
  if (!fs.existsSync(STORAGE_FILE)) {
    return [];
  }

  const records = JSON.parse(
    fs.readFileSync(STORAGE_FILE, "utf-8")
  ) as ReviewRecord[];

  // Keep older saved records compatible with the new structure.
  return records.map((record) => ({
    ...record,
    draftVersions: record.draftVersions ?? [],
    feedbackHistory: record.feedbackHistory ?? [],
    audit: record.audit ?? []
  }));
}

function writeRecords(records: ReviewRecord[]): void {
  fs.mkdirSync(DATA_DIR, { recursive: true });

  const temporaryFile = `${STORAGE_FILE}.tmp`;
  fs.writeFileSync(temporaryFile, JSON.stringify(records, null, 2));
  fs.renameSync(temporaryFile, STORAGE_FILE);
}

function readAutonomyStats(): AutonomyStat[] {
  if (!fs.existsSync(AUTONOMY_FILE)) {
    return [];
  }

  return JSON.parse(
    fs.readFileSync(AUTONOMY_FILE, "utf-8")
  ) as AutonomyStat[];
}

function writeAutonomyStats(stats: AutonomyStat[]): void {
  fs.mkdirSync(DATA_DIR, { recursive: true });

  const temporaryFile = `${AUTONOMY_FILE}.tmp`;
  fs.writeFileSync(temporaryFile, JSON.stringify(stats, null, 2));
  fs.renameSync(temporaryFile, AUTONOMY_FILE);
}

function getCategory(record: ReviewRecord): string {
  return String(record.result?.classification?.intent ?? "general");
}

function isHighRisk(record: ReviewRecord): boolean {
  return record.result?.classification?.risk === "high";
}

export function getAllReviews(): ReviewRecord[] {
  return readRecords();
}

export function getReviewById(id: string): ReviewRecord | undefined {
  return readRecords().find((record) => record.id === id);
}

export function saveProcessedEmail(
  email: IncomingEmail,
  result: Record<string, any>
): ReviewRecord {
  const records = readRecords();
  const existing = records.find((record) => record.id === email.id);

  if (existing) {
    return existing;
  }

  const initialDraft =
    typeof result.draft === "string" ? result.draft : null;

  const record: ReviewRecord = {
    id: email.id,
    email,
    result,
    reviewStatus: result.status === "escalated" ? "escalated" : "pending",
    reviewerNote: null,
    draftVersions: initialDraft
      ? [{
          version: 1,
          content: initialDraft,
          timestamp: new Date().toISOString()
        }]
      : [],
    feedbackHistory: [],
    audit: [
      {
        action: "processed",
        note: null,
        timestamp: new Date().toISOString()
      }
    ]
  };

  records.push(record);
  writeRecords(records);

  return record;
}

export function updateDraft(
  id: string,
  content: string
): ReviewRecord {
  const records = readRecords();
  const record = records.find((item) => item.id === id);

  if (!record) {
    throw new Error("Email not found");
  }

  if (!content.trim()) {
    throw new Error("Draft content cannot be empty");
  }

  if (record.reviewStatus === "approved" ||
      record.reviewStatus === "rejected") {
    throw new Error("Cannot edit a draft after a final review decision");
  }

  const version = record.draftVersions.length + 1;
  const timestamp = new Date().toISOString();

  record.result.draft = content;
  record.draftVersions.push({
    version,
    content,
    timestamp
  });

  record.audit.push({
    action: "draft_updated",
    note: `Draft version ${version} created`,
    timestamp
  });

  writeRecords(records);
  return record;
}

export function addReviewerFeedback(
  id: string,
  feedback: string
): ReviewRecord {
  const records = readRecords();
  const record = records.find((item) => item.id === id);

  if (!record) {
    throw new Error("Email not found");
  }

  if (!feedback.trim()) {
    throw new Error("Feedback cannot be empty");
  }

  const timestamp = new Date().toISOString();

  record.feedbackHistory.push({
    feedback,
    timestamp
  });

  record.audit.push({
    action: "feedback_submitted",
    note: feedback,
    timestamp
  });

  writeRecords(records);
  return record;
}

export function reviewEmail(
  id: string,
  action: ReviewAction,
  note: string,
  unchangedDraft = false
): ReviewRecord {
  const records = readRecords();
  const record = records.find((item) => item.id === id);

  if (!record) {
    throw new Error("Email not found");
  }

  if (record.reviewStatus !== "pending" &&
      record.reviewStatus !== "escalated") {
    throw new Error("This email has already received a final review decision");
  }

  const timestamp = new Date().toISOString();

  record.reviewStatus = action;
  record.reviewerNote = note;

  record.audit.push({
    action,
    note,
    timestamp,
    unchangedDraft: action === "approved" ? unchangedDraft : false
  });

  // Only low/medium-risk approvals with an explicitly unchanged
  // draft can increase the category's autonomy counter.
  const category = getCategory(record);
  const stats = readAutonomyStats();

  let stat = stats.find((item) => item.category === category);

  if (!stat) {
    stat = {
      category,
      consecutiveUnchangedApprovals: 0,
      eligible: false,
      updatedAt: timestamp
    };
    stats.push(stat);
  }

  const knowledge = record.result?.knowledge;

  const hasVerifiedEvidence =
    Boolean(knowledge) &&
    typeof record.result?.draft === "string" &&
    record.result.draft.trim().length > 0 &&
    knowledge.model_provider !== "mock" &&
    knowledge.insufficient_evidence === false &&
    knowledge.escalation_required === false;

  if (
    action === "approved" &&
    unchangedDraft &&
    !isHighRisk(record) &&
    hasVerifiedEvidence
  ) {
    stat.consecutiveUnchangedApprovals++;
  } else {
    stat.consecutiveUnchangedApprovals = 0;
  }

  stat.eligible =
    stat.consecutiveUnchangedApprovals >= AUTONOMY_THRESHOLD;

  stat.updatedAt = timestamp;

  writeRecords(records);
  writeAutonomyStats(stats);

  return record;
}

export function getAutonomyStats(): AutonomyStat[] {
  return readAutonomyStats().map((stat) => ({
    ...stat,
    eligible:
      stat.consecutiveUnchangedApprovals >= AUTONOMY_THRESHOLD
  }));
}

export function getAutonomyEligibility(category: string) {
  const stat = readAutonomyStats().find(
    (item) => item.category === category
  );

  const count = stat?.consecutiveUnchangedApprovals ?? 0;

  return {
    category,
    consecutiveUnchangedApprovals: count,
    threshold: AUTONOMY_THRESHOLD,
    eligible: count >= AUTONOMY_THRESHOLD
  };
}
