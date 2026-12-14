
import { Router } from "express";
import { processIncomingEmail } from "../services/inboxProcessor";
import { sampleEmails } from "../data/sampleEmails";
import {
  getAllReviews,
  getReviewById,
  reviewEmail,
  saveProcessedEmail,
  updateDraft,
  addReviewerFeedback,
  getAutonomyStats,
  getAutonomyEligibility
} from "../services/reviewService";

const router = Router();

router.post("/seed", async (_req, res) => {
  const results = {
    total: sampleEmails.length,
    processed: 0,
    skipped: 0,
    failed: 0
  };

  for (const email of sampleEmails) {
    try {
      if (getReviewById(email.id)) {
        results.skipped++;
        continue;
      }

      const result = await processIncomingEmail(email);
      saveProcessedEmail(email, result);
      results.processed++;
    } catch (error) {
      results.failed++;
      console.error(`Failed to process ${email.id}:`, error);
    }
  }

  return res.status(200).json({
    message: "Sample email seeding completed",
    ...results
  });
});

router.post("/process", async (req, res) => {
  try {
    const { id, customerName, from, subject, body } = req.body ?? {};

    if (!id || !customerName || !from || !subject || !body) {
      return res.status(400).json({
        error: "id, customerName, from, subject and body are required"
      });
    }

    const existing = getReviewById(String(id));

    if (existing) {
      return res.status(200).json({
        message: "Email was already processed",
        record: existing
      });
    }

    const email = {
      id: String(id),
      customerName: String(customerName),
      from: String(from),
      subject: String(subject),
      body: String(body)
    };

    const result = await processIncomingEmail(email);
    const record = saveProcessedEmail(email, result);

    return res.status(201).json({
      message: "Email processed successfully",
      record
    });
  } catch (error) {
    return res.status(502).json({
      error: "Email processing failed",
      details: error instanceof Error ? error.message : "Unknown error"
    });
  }
});

router.get("/", (_req, res) => {
  const emails = getAllReviews();

  return res.json({
    count: emails.length,
    emails
  });
});

// Autonomy statistics
router.get("/autonomy", (_req, res) => {
  return res.json({
    threshold: 20,
    categories: getAutonomyStats()
  });
});

router.get("/autonomy/:category", (req, res) => {
  return res.json(getAutonomyEligibility(req.params.category));
});

// Update a draft and preserve its previous versions.
router.patch("/:id/draft", (req, res) => {
  const { content } = req.body ?? {};

  if (typeof content !== "string" || !content.trim() || content.length > 10000) {
    return res.status(400).json({
      error: "Draft content must be a non-empty string of at most 10000 characters"
    });
  }

  try {
    const record = updateDraft(req.params.id, content);

    return res.json({
      message: "Draft updated and version saved",
      versions: record.draftVersions,
      record
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Draft update failed";

    return res.status(message === "Email not found" ? 404 : 409).json({
      error: message
    });
  }
});

// Save reviewer feedback.
router.post("/:id/feedback", (req, res) => {
  const { feedback } = req.body ?? {};

  if (typeof feedback !== "string" || !feedback.trim() || feedback.length > 2000) {
    return res.status(400).json({
      error: "Feedback must be a non-empty string of at most 2000 characters"
    });
  }

  try {
    const record = addReviewerFeedback(req.params.id, feedback);

    return res.json({
      message: "Reviewer feedback saved",
      feedbackHistory: record.feedbackHistory
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Feedback submission failed";

    return res.status(message === "Email not found" ? 404 : 400).json({
      error: message
    });
  }
});

router.get("/:id", (req, res) => {
  const record = getReviewById(req.params.id);

  if (!record) {
    return res.status(404).json({ error: "Email not found" });
  }

  return res.json(record);
});

router.patch("/:id/review", (req, res) => {
  const { action, note = "", unchangedDraft = false } = req.body ?? {};

  if (!["approved", "rejected", "escalated"].includes(action)) {
    return res.status(400).json({
      error: "Action must be approved, rejected, or escalated"
    });
  }

  if (typeof note !== "string" || note.length > 2000) {
    return res.status(400).json({
      error: "Reviewer note must be a string of at most 2000 characters"
    });
  }

  if (typeof unchangedDraft !== "boolean") {
    return res.status(400).json({
      error: "unchangedDraft must be true or false"
    });
  }

  try {
    const updated = reviewEmail(
      req.params.id,
      action,
      note,
      unchangedDraft
    );

    return res.json({
      message: "Review decision saved",
      record: updated
    });
  } catch (error) {
    const message =
      error instanceof Error ? error.message : "Review failed";

    return res.status(message === "Email not found" ? 404 : 409).json({
      error: message
    });
  }
});

export default router;
