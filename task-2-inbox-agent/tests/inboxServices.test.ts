import { test } from "node:test";
import assert from "node:assert/strict";

import { classifyEmail } from "../src/services/classificationService";
import { generateEmailDraft } from "../src/services/draftService";
import type { KnowledgeResult } from "../src/services/knowledgeBrainService";

function createKnowledgeResult(
  overrides: Partial<KnowledgeResult> = {}
): KnowledgeResult {
  return {
    question: "How can I update my account?",
    answer: "Open your account dashboard and select Update Profile [1].",
    citations: ["[1]"],
    insufficient_evidence: false,
    escalation_required: false,
    escalation_reason: null,
    sources: [
      {
        citation: "[1]",
        title: "Account Dashboard - Update Profile",
        source_url: "https://example.com/profile",
        content: "Members can update their profile from the dashboard."
      }
    ],
    source_count: 1,
    model_provider: "claude",
    ...overrides
  };
}

// --------------------------------------------------
// EMAIL INTENT CLASSIFICATION
// --------------------------------------------------

test("Classifies billing emails", () => {
  assert.equal(classifyEmail("Invoice payment", "I need help with my invoice.").intent, "billing");
});

test("Classifies refund requests as billing", () => {
  assert.equal(classifyEmail("Refund request", "Please refund my payment.").intent, "billing");
});

test("Classifies sales enquiries", () => {
  assert.equal(classifyEmail("Pricing enquiry", "I want to know your pricing.").intent, "sales");
});

test("Classifies demo requests as sales", () => {
  assert.equal(classifyEmail("Product demo", "I would like to book a demo.").intent, "sales");
});

test("Classifies technical issues", () => {
  assert.equal(classifyEmail("API error", "The integration has an error.").intent, "technical");
});

test("Classifies bug reports as technical", () => {
  assert.equal(classifyEmail("Bug report", "There is a bug in the application.").intent, "technical");
});

test("Classifies support requests", () => {
  assert.equal(classifyEmail("Need help", "I need support with my account.").intent, "support");
});

test("Classifies general emails when no intent keyword matches", () => {
  assert.equal(classifyEmail("Hello", "I wanted to share some information.").intent, "general");
});

// --------------------------------------------------
// EMAIL RISK CLASSIFICATION
// --------------------------------------------------

test("Classifies ordinary emails as low risk", () => {
  assert.equal(classifyEmail("Account question", "Please explain my account settings.").risk, "low");
});

test("Classifies complaints as medium risk", () => {
  assert.equal(classifyEmail("Complaint", "I want to make a complaint.").risk, "medium");
});

test("Classifies cancellation requests as medium risk", () => {
  assert.equal(classifyEmail("Cancel subscription", "Please cancel my subscription.").risk, "medium");
});

test("Classifies legal threats as high risk", () => {
  assert.equal(classifyEmail("Legal action", "I am considering legal action.").risk, "high");
});

test("Classifies security breaches as high risk", () => {
  assert.equal(classifyEmail("Security breach", "We have experienced a security breach.").risk, "high");
});

test("Requires human review for high-risk emails", () => {
  assert.equal(classifyEmail("Fraud report", "I want to report fraud.").requiresHumanReview, true);
});

test("Does not automatically require human review for low-risk classification", () => {
  assert.equal(classifyEmail("General question", "I have a simple question.").requiresHumanReview, false);
});

// --------------------------------------------------
// EMAIL URGENCY CLASSIFICATION
// --------------------------------------------------

test("Classifies urgent emails as high urgency", () => {
  assert.equal(classifyEmail("Urgent request", "Please resolve this immediately.").urgency, "high");
});

test("Classifies emergency messages as high urgency", () => {
  assert.equal(classifyEmail("Emergency", "This is an emergency.").urgency, "high");
});

test("Classifies no-rush emails as low urgency", () => {
  assert.equal(classifyEmail("General question", "There is no rush.").urgency, "low");
});

test("Uses normal urgency when no urgency keyword matches", () => {
  assert.equal(classifyEmail("Account question", "Please explain the process.").urgency, "normal");
});

// --------------------------------------------------
// SAFE DRAFT GENERATION
// --------------------------------------------------

test("Escalates when Knowledge Brain runs in mock mode", () => {
  const result = generateEmailDraft(
    "Alex",
    classifyEmail("Account question", "Please help me."),
    createKnowledgeResult({ model_provider: "mock" })
  );

  assert.equal(result.draft, null);
  assert.equal(result.status, "escalated");
  assert.match(result.reviewReason ?? "", /mock mode/i);
});

test("Escalates when supporting evidence is insufficient", () => {
  const result = generateEmailDraft(
    "Alex",
    classifyEmail("Account question", "Please help me."),
    createKnowledgeResult({ insufficient_evidence: true })
  );

  assert.equal(result.draft, null);
  assert.equal(result.status, "escalated");
});

test("Escalates when Knowledge Brain requires escalation", () => {
  const result = generateEmailDraft(
    "Alex",
    classifyEmail("Account question", "Please help me."),
    createKnowledgeResult({ escalation_required: true })
  );

  assert.equal(result.draft, null);
  assert.equal(result.status, "escalated");
});

test("Does not generate drafts for high-risk emails", () => {
  const result = generateEmailDraft(
    "Alex",
    classifyEmail("Fraud report", "I want to report fraud."),
    createKnowledgeResult()
  );

  assert.equal(result.draft, null);
  assert.equal(result.status, "escalated");
  assert.match(result.reviewReason ?? "", /high-risk email/i);
});

test("Generates a draft when evidence is available and verified", () => {
  const result = generateEmailDraft(
    "Alex",
    classifyEmail("Account question", "How do I update my profile?"),
    createKnowledgeResult()
  );

  assert.equal(result.status, "ready_for_review");
  assert.ok(result.draft);
  assert.match(result.draft, /Hello Alex/);
  assert.match(result.draft, /Update Profile/);
});

test("Requires human approval even for successfully generated drafts", () => {
  const result = generateEmailDraft(
    "Alex",
    classifyEmail("Account question", "How do I update my profile?"),
    createKnowledgeResult()
  );

  assert.equal(result.requiresHumanReview, true);
  assert.match(result.reviewReason ?? "", /human approval/i);
});

test("Includes internal evidence references in generated drafts", () => {
  const result = generateEmailDraft(
    "Alex",
    classifyEmail("Account question", "How do I update my profile?"),
    createKnowledgeResult()
  );

  assert.match(result.draft ?? "", /\[1\]/);
  assert.match(result.draft ?? "", /Account Dashboard/);
});
