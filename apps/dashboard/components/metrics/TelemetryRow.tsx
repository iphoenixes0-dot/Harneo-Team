"use client";

import { useMemo } from "react";
import type { Deal, RevenueSnapshot } from "@/lib/types";

interface MetricCardProps {
  label: string;
  value: string;
  change: string;
  changeUp?: boolean;
  sparkData: number[];
  color?: "green" | "cyan" | "amber";
}

const SPARK_COLOR = { green: "#00ff41", cyan: "#00d4ff", amber: "#ffaa00" };

function Sparkline({ data, color }: { data: number[]; color: string }) {
  const w = 100;
  const h = 28;
  const min = Math.min(...data);
  const max = Math.max(...data);
  const xStep = w / (data.length - 1);
  const pts = data.map((v, i) => {
    const x = i * xStep;
    const y = h - ((v - min) / (max - min || 1)) * (h - 4) - 2;
    return [x.toFixed(1), y.toFixed(1)] as [string, string];
  });
  const lineD = pts.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x},${y}`).join(" ");
  const last = pts[pts.length - 1];
  const fillD = `${lineD} L${last[0]},${h} L0,${h} Z`;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" className="w-full h-7 mt-2">
      <defs>
        <linearGradient id={`sg-${color}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.3" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={fillD} fill={`url(#sg-${color})`} />
      <path d={lineD} fill="none" stroke={color} strokeWidth="1.2" strokeLinejoin="round" />
      <circle cx={last[0]} cy={last[1]} r="2" fill={color} />
    </svg>
  );
}

function MetricCard({ label, value, change, changeUp, sparkData, color = "green" }: MetricCardProps) {
  const c = SPARK_COLOR[color];
  const valueColor = color === "cyan" ? "text-cyan" : color === "amber" ? "text-warning" : "text-green";
  return (
    <div className="panel p-3.5 hover:shadow-panel transition-shadow cursor-default">
      {/* corner decorations */}
      {["tl", "tr", "bl", "br"].map((pos) => (
        <span
          key={pos}
          className={`absolute w-2 h-2 border-green-dim border-solid pointer-events-none
            ${pos === "tl" ? "top-0 left-0 border-t border-l" : ""}
            ${pos === "tr" ? "top-0 right-0 border-t border-r" : ""}
            ${pos === "bl" ? "bottom-0 left-0 border-b border-l" : ""}
            ${pos === "br" ? "bottom-0 right-0 border-b border-r" : ""}
          `}
        />
      ))}
      <div className="font-display text-[9px] tracking-[3px] text-muted uppercase mb-1.5">{label}</div>
      <div className={`metric-value mb-1 ${valueColor}`} style={{ textShadow: `0 0 15px ${c}40` }}>
        {value}
      </div>
      <div className={`text-[9px] tracking-[1px] ${changeUp ? "text-green" : "text-danger"}`}>{change}</div>
      <Sparkline data={sparkData} color={c} />
    </div>
  );
}

interface Props {
  snapshot?: RevenueSnapshot;
  deals: Deal[];
}

export function TelemetryRow({ snapshot, deals }: Props) {
  const stageCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const d of deals) counts[d.stage] = (counts[d.stage] ?? 0) + 1;
    return counts;
  }, [deals]);

  const totalRev = snapshot?.total_revenue_usd ?? 0;
  const margin = snapshot?.avg_margin_pct ?? 0;
  const convRate = snapshot?.conversion_rate_pct ?? 0;

  return (
    <div className="grid grid-cols-6 gap-2">
      <MetricCard
        label="TOTAL DEALS"
        value={String(snapshot?.total_deals ?? deals.length)}
        change="▲ updated live"
        changeUp
        sparkData={[180, 195, 210, 225, 234, 241, snapshot?.total_deals ?? 247]}
        color="green"
      />
      <MetricCard
        label="ACTIVE PIPELINE"
        value={`$${((snapshot?.active ?? 0) * (snapshot?.avg_deal_value_usd ?? 0) / 1000).toFixed(0)}K`}
        change="▲ active deals"
        changeUp
        sparkData={[1100, 1250, 1400, 1600, 1700, 1780, 1840]}
        color="cyan"
      />
      <MetricCard
        label="CLOSED WON"
        value={String(snapshot?.closed_won ?? 0)}
        change="▲ this period"
        changeUp
        sparkData={[48, 55, 63, 71, 78, 84, snapshot?.closed_won ?? 89]}
        color="green"
      />
      <MetricCard
        label="CONVERSION RATE"
        value={`${convRate.toFixed(1)}%`}
        change={convRate > 30 ? "▲ above target" : "▼ below target"}
        changeUp={convRate > 30}
        sparkData={[29, 31, 32, 33, 34, 35, convRate]}
        color="amber"
      />
      <MetricCard
        label="AVG MARGIN"
        value={`${margin.toFixed(1)}%`}
        change={margin > 18 ? "▲ on track" : "▼ vs target"}
        changeUp={margin > 18}
        sparkData={[20, 19.5, 19, 18.8, 18.9, 18.5, margin]}
        color="green"
      />
      <MetricCard
        label="REVENUE TOTAL"
        value={totalRev >= 1000 ? `$${(totalRev / 1000).toFixed(0)}K` : `$${totalRev.toFixed(0)}`}
        change="▲ all-time"
        changeUp
        sparkData={[180, 210, 250, 295, 340, 395, totalRev / 1000]}
        color="cyan"
      />
    </div>
  );
}
