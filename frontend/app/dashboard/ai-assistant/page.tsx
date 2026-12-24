"use client";

import { AlertCircle, Bot, Loader2, Send } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Select, Textarea } from "@/components/ui/input";
import { useLanguage } from "@/hooks/use-language";
import { ApiError } from "@/lib/api";
import { aiApi, type AIStatus } from "@/lib/api-phase4";

const QUICK_PROMPTS = [
  "How can I increase my sales this month?",
  "Which products are running low on stock?",
  "Summarize my last 30 days business performance.",
  "Write a short WhatsApp promotional message in Marathi.",
  "Suggest festival campaign ideas for my business.",
];

export default function AIAssistantPage() {
  const { locale } = useLanguage();
  const [status, setStatus] = useState<AIStatus | null>(null);
  const [language, setLanguage] = useState<"en" | "mr" | "hi">(locale);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLanguage(locale);
  }, [locale]);

  useEffect(() => {
    aiApi
      .status()
      .then((res) => setStatus(res.data))
      .catch(() => undefined);
  }, []);

  const handleAsk = async (e: FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    setLoading(true);
    setError(null);
    setAnswer(null);
    try {
      const res = await aiApi.ask(question.trim(), language);
      setAnswer(res.data.answer);
      const st = await aiApi.status();
      setStatus(st.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "AI assistant request failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-navy">
            <Bot className="h-6 w-6 text-primary" />
            AI Business Assistant
          </h1>
          <p className="text-sm text-text-secondary">
            Context-aware help using your business catalogue &amp; metrics (customer PII is never sent to AI).
          </p>
        </div>
        {status && (
          <Badge variant={status.configured ? "success" : "warning"}>
            {status.configured
              ? `${status.provider.toUpperCase()} · ${status.monthly_used}/${status.monthly_limit} this month`
              : "AI Provider Not Configured"}
          </Badge>
        )}
      </div>

      {status && !status.configured && (
        <div className="rounded-2xl border border-warning/30 bg-warning-soft px-4 py-3 text-sm text-warning">
          No external AI API key is configured in <code>backend/.env</code> yet (<code>AI_PROVIDER</code>,{" "}
          <code>GEMINI_API_KEY</code> or <code>OPENAI_API_KEY</code>). All non-AI features continue working normally.
        </div>
      )}

      <Card>
        <div className="mb-3 flex flex-wrap gap-2">
          {QUICK_PROMPTS.map((qp) => (
            <button
              key={qp}
              type="button"
              onClick={() => setQuestion(qp)}
              className="rounded-full border border-border-subtle bg-surface-muted px-3 py-1 text-xs font-medium text-navy hover:border-primary/40 cursor-pointer"
            >
              {qp}
            </button>
          ))}
        </div>

        <form onSubmit={handleAsk} className="space-y-3">
          <Textarea
            required
            placeholder="Ask a question about your sales, stock, marketing, or products..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Select
              className="w-44"
              value={language}
              onChange={(e) => setLanguage(e.target.value as "en" | "mr" | "hi")}
            >
              <option value="en">English</option>
              <option value="mr">मराठी (Marathi)</option>
              <option value="hi">हिंदी (Hindi)</option>
            </Select>
            <Button type="submit" disabled={loading}>
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
              Ask Assistant
            </Button>
          </div>
        </form>
      </Card>

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {answer && (
        <Card className="border-primary/20 bg-white">
          <Badge variant="primary" className="mb-3">AI-Generated Suggestion (Always verify before acting)</Badge>
          <div className="whitespace-pre-wrap text-sm leading-relaxed text-navy">{answer}</div>
        </Card>
      )}
    </DashboardShell>
  );
}
