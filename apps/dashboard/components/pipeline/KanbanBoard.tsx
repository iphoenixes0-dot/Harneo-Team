"use client";

import { useMemo } from "react";
import type { Deal, DealStage } from "@/lib/types";

const STAGES: { key: DealStage; label: string; color: "green" | "cyan" | "amber" | "danger" }[] = [
  { key: "prospecting", label: "PROSPECTING", color: "green" },
  { key: "qualified", label: "QUALIFIED", color: "cyan" },
  { key: "supplier_matched", label: "SUPPLIER MATCHED", color: "cyan" },
  { key: "negotiating", label: "NEGOTIATING", color: "cyan" },
  { key: "proposal_sent", label: "PROPOSAL SENT", color: "amber" },
  { key: "closed_won", label: "CLOSED WON", color: "green" },
  { key: "closed_lost", label: "CLOSED LOST", color: "danger" },
];

const COUNT_COLOR: Record<string, string> = {
  green: "text-green",
  cyan: "text-cyan",
  amber: "text-warning",
  danger: "text-danger",
};

const CARD_COLOR: Record<string, string> = {
  green: "border-l-green-dim bg-[rgba(0,255,65,0.03)] border-[rgba(0,255,65,0.1)]",
  cyan: "border-l-cyan-dim bg-[rgba(0,212,255,0.03)] border-[rgba(0,212,255,0.1)]",
  amber: "border-l-warning bg-[rgba(255,170,0,0.03)] border-[rgba(255,170,0,0.1)]",
  danger: "border-l-danger bg-[rgba(255,58,58,0.03)] border-[rgba(255,58,58,0.1)]",
};

interface Props {
  deals: Deal[];
  loading?: boolean;
}

export function KanbanBoard({ deals, loading }: Props) {
  const byStage = useMemo(() => {
    const map: Record<DealStage, Deal[]> = {} as Record<DealStage, Deal[]>;
    for (const s of STAGES) map[s.key] = [];
    for (const d of deals) {
      if (map[d.stage]) map[d.stage].push(d);
    }
    return map;
  }, [deals]);

  const total = deals.length || 1;

  return (
    <div className="grid grid-cols-7 gap-2">
      {STAGES.map(({ key, label, color }) => {
        const stageDeal = byStage[key];
        const count = stageDeal.length;
        const pct = Math.round((count / total) * 100);
        const isNegotiating = key === "negotiating";
        const isWon = key === "closed_won";
        const isLost = key === "closed_lost";

        return (
          <div
            key={key}
            className={`panel p-2.5 min-h-[180px] relative
              ${isNegotiating ? "border-[rgba(0,212,255,0.3)]" : ""}
              ${isWon ? "border-[rgba(0,255,65,0.3)]" : ""}
              ${isLost ? "border-[rgba(255,58,58,0.2)]" : ""}
            `}
          >
            {/* Scan line on active stages */}
            {(isNegotiating || key === "prospecting") && (
              <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-[rgba(0,255,65,0.6)] to-transparent animate-scan-move pointer-events-none" />
            )}

            <div className="flex justify-between items-center mb-2.5 pb-1.5 border-b border-border">
              <span className="font-display text-[8px] tracking-[2px] text-muted font-semibold">{label}</span>
              <span className={`font-display font-bold text-[20px] leading-none ${COUNT_COLOR[color]}`}>{count}</span>
            </div>

            {loading ? (
              <div className="text-muted text-[8px]">Loading...</div>
            ) : (
              stageDeal.slice(0, 2).map((deal) => (
                <DealMiniCard key={deal.id} deal={deal} color={color} />
              ))
            )}

            {/* Progress bar */}
            <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-border">
              <div
                className={`h-full transition-all duration-700 ${
                  isLost
                    ? "bg-gradient-to-r from-[#661111] to-danger"
                    : isWon
                    ? "bg-gradient-to-r from-green-dim to-green"
                    : "bg-gradient-to-r from-green-dim to-cyan-dim"
                }`}
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

function DealMiniCard({ deal, color }: { deal: Deal; color: string }) {
  const budget =
    deal.revenue_usd > 0
      ? `$${(deal.revenue_usd / 1000).toFixed(0)}K`
      : deal.estimated_budget_usd > 0
      ? `~$${(deal.estimated_budget_usd / 1000).toFixed(0)}K`
      : "";

  return (
    <div className={`border border-l-2 p-1.5 mb-1.5 text-[9px] ${CARD_COLOR[color]}`}>
      <div className="text-[#c8ffd4] tracking-[1px] mb-0.5 font-bold">{deal.company}</div>
      <div className="text-muted text-[8px]">{deal.product_category || deal.product_description.slice(0, 24)}</div>
      {budget && (
        <div className="text-cyan font-bold text-[9px] mt-0.5">
          {budget}
          {deal.lead_score_total > 0 && ` | Score: ${Math.round(deal.lead_score_total)}`}
        </div>
      )}
    </div>
  );
}
