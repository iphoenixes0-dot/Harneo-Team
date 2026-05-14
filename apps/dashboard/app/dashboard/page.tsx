"use client";

import { useEffect, useState } from "react";
import useSWR from "swr";
import { dealsApi, suppliersApi } from "@/lib/api";
import type { Deal, RevenueSnapshot, Supplier, FeedEvent } from "@/lib/types";
import { TopBar } from "@/components/layout/TopBar";
import { TelemetryRow } from "@/components/metrics/TelemetryRow";
import { KanbanBoard } from "@/components/pipeline/KanbanBoard";
import { AgentGrid } from "@/components/agents/AgentGrid";
import { ScoringEngine } from "@/components/scoring/ScoringEngine";
import { SupplierNetwork } from "@/components/suppliers/SupplierNetwork";
import { RevenueIntelligence } from "@/components/metrics/RevenueIntelligence";
import { NegotiationFeed } from "@/components/feed/NegotiationFeed";

const fetcher = () => dealsApi.list({ page_size: 200 });
const snapshotFetcher = () => dealsApi.snapshot();
const supplierFetcher = () => suppliersApi.list();

export default function DashboardPage() {
  const { data: dealsData, isLoading: dealsLoading } = useSWR("deals", fetcher, { refreshInterval: 15_000 });
  const { data: snapshot } = useSWR<RevenueSnapshot>("snapshot", snapshotFetcher, { refreshInterval: 15_000 });
  const { data: suppliers } = useSWR<Supplier[]>("suppliers", supplierFetcher, { refreshInterval: 30_000 });
  const [feed, setFeed] = useState<FeedEvent[]>([]);

  // WebSocket live feed
  useEffect(() => {
    const wsBase = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
    const ws = new WebSocket(`${wsBase}/ws/feed`);
    ws.onmessage = (e) => {
      try {
        const ev = JSON.parse(e.data) as FeedEvent;
        if (ev.type === "deal_event") {
          setFeed((prev) => [ev, ...prev].slice(0, 20));
        }
      } catch {/* ignore */}
    };
    return () => ws.close();
  }, []);

  const deals: Deal[] = dealsData?.items ?? [];

  return (
    <div className="relative z-[1] max-w-[1920px] mx-auto px-3 pb-5">
      <TopBar />

      <div className="mt-3">
        <SectionHeader label="PIPELINE TELEMETRY" badge="LIVE" />
        <TelemetryRow snapshot={snapshot} deals={deals} />
      </div>

      <div className="mt-3">
        <SectionHeader label="DEAL PIPELINE" badge={`${deals.length} TOTAL`} />
        <KanbanBoard deals={deals} loading={dealsLoading} />
      </div>

      <div className="mt-3">
        <SectionHeader label="AGENT OPERATIONS" badge="7 DEPLOYED" />
        <AgentGrid />
      </div>

      <div className="mt-3 grid grid-cols-[2.2fr_1.8fr_1fr] gap-2.5">
        <div className="grid grid-cols-2 gap-2.5">
          <ScoringEngine deals={deals} />
          <NegotiationFeed events={feed} />
        </div>
        <RevenueIntelligence snapshot={snapshot} />
        <SupplierNetwork suppliers={suppliers ?? []} />
      </div>
    </div>
  );
}

function SectionHeader({ label, badge }: { label: string; badge?: string }) {
  return (
    <div className="flex items-center gap-2.5 mb-2.5">
      <span className="section-label">{label}</span>
      <div className="flex-1 h-px bg-gradient-to-r from-border to-transparent" />
      {badge && (
        <span className="text-[9px] px-2 py-0.5 border border-border text-green tracking-[2px]">
          {badge}
        </span>
      )}
    </div>
  );
}
