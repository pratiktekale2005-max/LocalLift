"use client";

import { Lightbulb, Loader2, RefreshCw, ThumbsUp, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { insightsApi, type BusinessInsightItem } from "@/lib/api-phase4";

export default function InsightsPage() {
  const [items, setItems] = useState<BusinessInsightItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await insightsApi.list();
      setItems(res.data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      await insightsApi.generate();
      await load();
    } finally {
      setGenerating(false);
    }
  };

  const handleUpdate = async (id: string, status: "useful" | "dismissed") => {
    await insightsApi.updateStatus(id, status);
    await load();
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Business Insights</h1>
          <p className="text-sm text-text-secondary">
            Actionable observations calculated directly from your real orders, enquiries, and stock levels.
          </p>
        </div>
        <Button onClick={() => void handleGenerate()} disabled={generating}>
          {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
          Refresh Insights
        </Button>
      </div>

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <Card className="py-12 text-center">
          <Lightbulb className="mx-auto h-10 w-10 text-primary/40" />
          <p className="mt-3 font-semibold text-navy">No insights generated yet</p>
          <p className="mt-1 text-sm text-text-secondary">Click “Refresh Insights” to analyze your last 30 days of business records.</p>
        </Card>
      ) : (
        <div className="space-y-4">
          {items.map((item) => (
            <Card key={item.id} className="p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-base font-semibold text-navy">{item.title}</h3>
                    <Badge variant={item.status === "useful" ? "success" : "primary"}>
                      {item.source === "rules" ? "Data-backed" : item.source}
                    </Badge>
                  </div>
                  <p className="text-xs text-text-secondary">Period: {item.date_range_label}</p>
                  <p className="text-sm text-navy">{item.explanation}</p>
                  <p className="text-sm text-primary">
                    <strong>Suggested action:</strong> {item.recommendation}
                  </p>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => void handleUpdate(item.id, "useful")}>
                    <ThumbsUp className="h-3.5 w-3.5" /> Useful
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => void handleUpdate(item.id, "dismissed")}>
                    <X className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </DashboardShell>
  );
}
