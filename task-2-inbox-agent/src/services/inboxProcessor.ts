
import { classifyEmail } from "./classificationService";
import { queryKnowledgeBrain } from "./knowledgeBrainService";
import { generateEmailDraft } from "./draftService";

export interface IncomingEmail {
  id: string;
  customerName: string;
  from: string;
  subject: string;
  body: string;
}

export async function processIncomingEmail(email: IncomingEmail) {
  const classification = classifyEmail(
    email.subject,
    email.body
  );

  // High-risk emails must not proceed to automated drafting.
  if (classification.requiresHumanReview) {
    return {
      email,
      classification,
      knowledge: null,
      draft: null,
      status: "escalated",
      reviewReason: "High-risk email requires human review."
    };
  }

  const knowledge = await queryKnowledgeBrain(
    `${email.subject}\n${email.body}`
  );

  const draftResult = generateEmailDraft(
    email.customerName,
    classification,
    knowledge
  );

  return {
    email,
    classification,
    knowledge,
    ...draftResult
  };
}
