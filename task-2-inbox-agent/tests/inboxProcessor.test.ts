import { test } from "node:test";
import assert from "node:assert/strict";

import { processIncomingEmail } from "../src/services/inboxProcessor";
import type { KnowledgeResult } from "../src/services/knowledgeBrainService";

const email = {
  id: "TEST-001",
  customerName: "Alex",
  from: "alex@example.com",
  subject: "How do I update my profile?",
  body: "Please help me update my account profile."
};

function createKnowledgeResult(
  overrides: Partial<KnowledgeResult> = {}
): KnowledgeResult {
  return {
    question: "How do I update my profile?",
    answer: "Open your dashboard and select Update Profile [1].",
    citations: ["[1]"],
    insufficient_evidence: false,
    escalation_required: false,
    escalation_reason: null,
    sources: [
      {
        citation: "[1]",
        title: "Account Dashboard - Update Profile",
        source_url: "https://example.com/profile",
        content: "Members can update their profile."
      }
    ],
    source_count: 1,
    model_provider: "claude",
    ...overrides
  };
}

function mockKnowledgeResponse(result: KnowledgeResult): Response {
  return new Response(JSON.stringify(result), {
    status: 200,
    headers: { "Content-Type": "application/json" }
  });
}

// Test 1: High-risk emails must not call Knowledge Brain.
test("Stops high-risk emails before calling Knowledge Brain", async (t) => {
  t.mock.method(globalThis, "fetch", async () => {
    throw new Error("Knowledge Brain must not be called for high-risk emails");
  });

  const result = await processIncomingEmail({
    ...email,
    subject: "Fraud report",
    body: "I want to report fraud."
  });

  assert.equal(result.status, "escalated");
  assert.equal(result.knowledge, null);
  assert.equal(result.draft, null);
  assert.equal(result.classification.risk, "high");
});

// Test 2: Normal-risk emails must call Knowledge Brain.
test("Queries Knowledge Brain for normal-risk emails", async (t) => {
  let requestedUrl = "";

  t.mock.method(globalThis, "fetch", async (url: string | URL | Request) => {
    requestedUrl = String(url);
    return mockKnowledgeResponse(createKnowledgeResult());
  });

  const result = await processIncomingEmail(email);

  assert.equal(requestedUrl, "http://127.0.0.1:8000/query");
  assert.ok(result.knowledge);
  assert.equal(result.classification.risk, "low");
});

// Test 3: Verified evidence should produce a draft requiring review.
test("Generates a human-review draft from verified Knowledge Brain evidence", async (t) => {
  t.mock.method(globalThis, "fetch", async () => {
    return mockKnowledgeResponse(createKnowledgeResult());
  });

  const result = await processIncomingEmail(email);

  assert.equal(result.status, "ready_for_review");
  assert.ok(result.draft);
  assert.equal(result.requiresHumanReview, true);
  assert.match(result.draft, /Hello Alex/);
});

// Test 4: Mock-mode evidence must not generate a customer-facing draft.
test("Escalates when Knowledge Brain returns mock-mode evidence", async (t) => {
  t.mock.method(globalThis, "fetch", async () => {
    return mockKnowledgeResponse(
      createKnowledgeResult({ model_provider: "mock" })
    );
  });

  const result = await processIncomingEmail(email);

  assert.equal(result.status, "escalated");
  assert.equal(result.draft, null);
  assert.match(result.reviewReason ?? "", /mock mode/i);
});

// Test 5: Insufficient evidence must prevent draft generation.
test("Escalates when Knowledge Brain returns insufficient evidence", async (t) => {
  t.mock.method(globalThis, "fetch", async () => {
    return mockKnowledgeResponse(
      createKnowledgeResult({ insufficient_evidence: true })
    );
  });

  const result = await processIncomingEmail(email);

  assert.equal(result.status, "escalated");
  assert.equal(result.draft, null);
});

// Test 6: Knowledge Brain HTTP failures must be propagated.
test("Propagates Knowledge Brain HTTP errors", async (t) => {
  t.mock.method(globalThis, "fetch", async () => {
    return new Response("Service unavailable", { status: 503 });
  });

  await assert.rejects(
    processIncomingEmail(email),
    /Knowledge Brain request failed: HTTP 503/
  );
});
