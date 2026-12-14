
export type EmailIntent =
  | "support"
  | "billing"
  | "sales"
  | "technical"
  | "general";

export type EmailRisk =
  | "low"
  | "medium"
  | "high";

export type EmailUrgency =
  | "low"
  | "normal"
  | "high";

export interface EmailClassification {
  intent: EmailIntent;
  risk: EmailRisk;
  urgency: EmailUrgency;
  requiresHumanReview: boolean;
}

export function classifyEmail(
  subject: string,
  body: string
): EmailClassification {
  const emailText = `${subject} ${body}`.toLowerCase();

  let intent: EmailIntent = "general";

  if (/invoice|payment|refund|billing|charge/.test(emailText)) {
    intent = "billing";
  } else if (/pricing|demo|purchase|subscription|sales/.test(emailText)) {
    intent = "sales";
  } else if (/error|bug|integration|api|technical/.test(emailText)) {
    intent = "technical";
  } else if (/help|support|issue|problem|not working/.test(emailText)) {
    intent = "support";
  }

  let risk: EmailRisk = "low";

  if (/legal action|lawsuit|data breach|security breach|fraud/.test(emailText)) {
    risk = "high";
  } else if (/complaint|cancel|dispute|unauthorized|angry/.test(emailText)) {
    risk = "medium";
  }

  let urgency: EmailUrgency = "normal";

  if (/urgent|immediately|asap|critical|emergency/.test(emailText)) {
    urgency = "high";
  } else if (/whenever|no rush|not urgent/.test(emailText)) {
    urgency = "low";
  }

  return {
    intent,
    risk,
    urgency,
    requiresHumanReview: risk === "high"
  };
}
