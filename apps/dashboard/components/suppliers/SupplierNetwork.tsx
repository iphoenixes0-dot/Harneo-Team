"use client";

import type { Supplier } from "@/lib/types";

const TIER_STYLE: Record<string, string> = {
  preferred: "text-warning border border-[rgba(255,170,0,0.4)] bg-[rgba(255,170,0,0.08)]",
  verified: "text-cyan border border-[rgba(0,212,255,0.4)] bg-[rgba(0,212,255,0.08)]",
  standard: "text-muted border border-border",
};

const DEMO_SUPPLIERS: Partial<Supplier>[] = [
  { id: "1", name: "FASTBOLT IND.", tier: "preferred", avg_margin_pct: 20, lead_time_days: 5, min_order_qty: 1000, reliability_score: 95 },
  { id: "2", name: "KOENIG METALS", tier: "verified", avg_margin_pct: 15, lead_time_days: 8, min_order_qty: 500, reliability_score: 82 },
  { id: "3", name: "DELTA ELECTRO", tier: "verified", avg_margin_pct: 17, lead_time_days: 12, min_order_qty: 200, reliability_score: 78 },
];

interface Props {
  suppliers: Supplier[];
}

export function SupplierNetwork({ suppliers }: Props) {
  const display = (suppliers.length > 0 ? suppliers : DEMO_SUPPLIERS).slice(0, 3) as Supplier[];

  return (
    <div className="panel p-3.5">
      <div className="panel-title">SUPPLIER NETWORK</div>
      <div className="flex flex-col gap-2">
        {display.map((s) => (
          <SupplierCard key={s.id} supplier={s} />
        ))}
      </div>
    </div>
  );
}

function SupplierCard({ supplier: s }: { supplier: Supplier }) {
  const tierClass = TIER_STYLE[s.tier] ?? TIER_STYLE.standard;
  const reliability = s.reliability_score ?? 0;

  return (
    <div className="bg-[rgba(0,255,65,0.02)] border border-border p-2.5 hover:border-[rgba(0,212,255,0.3)] transition-colors">
      <div className="flex justify-between items-center mb-1.5">
        <span className="font-display font-bold text-[12px] text-[#c8ffd4] tracking-[1px]">{s.name}</span>
        <span className={`font-display text-[7px] tracking-[2px] px-1.5 py-0.5 font-bold ${tierClass}`}>
          {(s.tier ?? "standard").toUpperCase()}
        </span>
      </div>
      <div className="flex gap-3 mb-1.5">
        {[
          ["MARGIN", `${s.avg_margin_pct ?? 0}%`],
          ["LEAD", `${s.lead_time_days ?? 0}D`],
          ["MOQ", s.min_order_qty && s.min_order_qty >= 1000 ? `${s.min_order_qty / 1000}K` : String(s.min_order_qty ?? 0)],
        ].map(([label, val]) => (
          <div key={label} className="flex flex-col gap-0.5">
            <span className="text-[7px] text-muted tracking-[1px] uppercase">{label}</span>
            <span className="font-display font-bold text-[13px] text-green">{val}</span>
          </div>
        ))}
      </div>
      <div className="flex items-center gap-1.5">
        <span className="text-[7px] text-muted">RELIABILITY</span>
        <div className="flex-1 h-0.5 bg-[rgba(0,255,65,0.07)] border border-border overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-green-dim to-green"
            style={{ width: `${reliability}%` }}
          />
        </div>
        <span className="text-[8px] text-muted w-10 text-right">{reliability}/100</span>
      </div>
    </div>
  );
}
