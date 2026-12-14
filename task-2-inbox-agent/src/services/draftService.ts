
import type { EmailClassification } from "./classificationService";
import type { KnowledgeResult } from "./knowledgeBrainService";

export interface DraftResult {
  draft: string | null;
  requiresHumanReview: boolean;
  reviewReason: string | null;
  status: "ready_for_review" | "escalated";
}

export function generateEmailDraft(
  customerName: string,
  classification: EmailClassification,
  knowledge: KnowledgeResult
): DraftResult {
  const mustReview =
    classification.requiresHumanReview ||
    knowledge.insufficient_evidence ||
    knowledge.escalation_required ||
    knowledge.model_provider === "mock";

  if (mustReview) {
    const reasons: string[] = [];

    if (classification.requiresHumanReview) {
      reasons.push("High-risk email");
    }

    if (knowledge.insufficient_evidence) {
      reasons.push("Insufficient supporting evidence");
    }

    if (knowledge.escalation_required) {
      reasons.push("Knowledge Brain requires escalation");
    }

    if (knowledge.model_provider === "mock") {
      reasons.push("Knowledge Brain is running in mock mode");
    }

    return {
      draft: null,
      requiresHumanReview: true,
      reviewReason: reasons.join("; "),
      status: "escalated"
    };
  }

  const sourceList = knowledge.sources
    .map((source) => `${source.citation} ${source.title}`)
    .join("\n");

  const draft = [
    `Hello ${customerName},`,
    "",
    "Thank you for contacting our support team.",
    "",
    knowledge.answer,
    "",
    "Please let us know if you need any further clarification.",
    "",
    "Best regards,",
    "Customer Support Team",
    "",
    "Internal evidence references:",
    sourceList
  ].join("\n");

  return {
    draft,
    requiresHumanReview: true,
    reviewReason: "Customer-facing draft requires human approval before sending.",
    status: "ready_for_review"
  };
}
