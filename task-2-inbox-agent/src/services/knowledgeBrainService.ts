
const KNOWLEDGE_BRAIN_URL =
  process.env.KNOWLEDGE_BRAIN_URL || "http://127.0.0.1:8000";

export interface KnowledgeSource {
  citation: string;
  title: string;
  source_url: string;
  content?: string;
}

export interface KnowledgeResult {
  question: string;
  answer: string;
  citations: string[];
  insufficient_evidence: boolean;
  escalation_required: boolean;
  escalation_reason: string | null;
  escalation_id?: string | null;
  sources: KnowledgeSource[];
  source_count: number;
  model_provider: string;
}

export async function queryKnowledgeBrain(
  question: string
): Promise<KnowledgeResult> {
  const response = await fetch(
    `${KNOWLEDGE_BRAIN_URL}/query`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ question }),
      signal: AbortSignal.timeout(30000)
    }
  );

  if (!response.ok) {
    throw new Error(
      `Knowledge Brain request failed: HTTP ${response.status}`
    );
  }

  return (await response.json()) as KnowledgeResult;
}
