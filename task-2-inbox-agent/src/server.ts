
import express from "express";
import cors from "cors";
import emailRoutes from "./routes/emailRoutes";

const app = express();
const PORT = Number(process.env.PORT) || 3000;

app.use(cors());
app.use(express.json({ limit: "1mb" }));

app.get("/health", (_req, res) => {
  res.json({
    status: "healthy",
    service: "inbox-agent",
    version: "1.0.0"
  });
});

app.use("/emails", emailRoutes);

app.listen(PORT, () => {
  console.log(`Inbox Agent running on port ${PORT}`);
});
