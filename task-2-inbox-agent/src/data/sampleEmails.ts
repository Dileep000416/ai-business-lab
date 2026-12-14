
import type { IncomingEmail } from "../services/inboxProcessor";

const templates = [
  {
    subject: "Unable to access my account",
    body: "I cannot log in to my account. Please help me resolve this issue.",
    category: "support"
  },
  {
    subject: "Request for invoice",
    body: "Could you please share the invoice for my recent payment?",
    category: "billing"
  },
  {
    subject: "Interested in your pricing",
    body: "I would like to know more about your pricing and subscription plans.",
    category: "sales"
  },
  {
    subject: "API integration error",
    body: "We are receiving an error while integrating your API. Please investigate.",
    category: "technical"
  },
  {
    subject: "General product enquiry",
    body: "I would like more information about the services you provide.",
    category: "general"
  },
  {
    subject: "Urgent payment issue",
    body: "My payment failed and this is urgent. Please investigate immediately.",
    category: "billing"
  },
  {
    subject: "Formal legal complaint",
    body: "We are considering legal action regarding this unresolved matter.",
    category: "high-risk"
  },
  {
    subject: "Possible security breach",
    body: "I suspect a security breach involving my account. Please investigate immediately.",
    category: "high-risk"
  },
  {
    subject: "Request to cancel subscription",
    body: "I would like to cancel my subscription and understand the refund process.",
    category: "billing"
  },
  {
    subject: "Technical issue with integration",
    body: "Our integration is not working correctly. Please help us troubleshoot.",
    category: "technical"
  }
];

export const sampleEmails: IncomingEmail[] = Array.from(
  { length: 50 },
  (_, index) => {
    const template = templates[index % templates.length];

    return {
      id: `EMAIL-${String(index + 1).padStart(3, "0")}`,
      customerName: `Customer ${index + 1}`,
      from: `customer${index + 1}@example.com`,
      subject: template.subject,
      body: template.body
    };
  }
);
