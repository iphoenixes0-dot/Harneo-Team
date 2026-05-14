"use client";

import type { RevenueSnapshot } from "@/lib/types";

const WEEKS = ["W1", "", "W3", "", "W5", "", "W7", "", "W9", "", "W11", "W12"];
const REVENUE = [28, 35, 42, 38, 51, 60, 72, 68, 82, 91, 103, 412];
const MARGIN = [4.8, 6.1, 7.4, 6.5, 9.2, 10.8, 13.1, 11.9, 15.2, 16.8, 19.4, 75.8];

const CATEGORIES = [
  { name: "FASTNRS", height: 52, color: "bg-gradient-to-t from-green-dim to-green" },
  { name: "ELECTRNC", height: 38, color: "bg-gradient-to-t from-cyan-dim to-cyan" },
  { name: "METALS", height: 44, color: "bg-gradient-to-t from-[#cc8800] to-warning" },
  { name: "PLASTICS", height: 28, color: "bg-gradient-to-t from-[#8844cc] to-[#aa66ff]" },
  { name: "HYDRAULC", height: 19, color: "bg-gradient-to-t from-[#cc3322] to-[#ff6644]" },
];

function buildSVG(): { revLine: string; revFill: string; marginLine: string; lastPt: [number, number] } {
  const w = 300;
  const h = 100;
  const pad = 10;
  const maxRev = Math.max(...REVENUE);
  const maxMrg = Math.max(...MARGIN);
  const n = REVENUE.length;
  const xStep = (w - pad * 2) / (n - 1);

  const revPts = REVENUE.map((v, i) => [
    pad + i * xStep,
    h - pad - (v / maxRev) * (h - pad * 2),
  ]);
  const mrgPts = MARGIN.map((v, i) => [
    pad + i * xStep,
    h - pad - (v / maxMrg) * (h - pad * 2),
  ]);

  const toD = (pts: number[][], close?: [number, number]) => {
    let d = pts.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
    if (close) d += ` L${close[0]},${h - pad} L${pad},${h - pad} Z`;
    return d;
  };

  const last = revPts[n - 1];
  return {
    revLine: toD(revPts),
    revFill: toD(revPts, [last[0], last[1]]),
    marginLine: toD(mrgPts),
    lastPt: [last[0], last[1]],
  };
}

interface Props {
  snapshot?: RevenueSnapshot;
}

export function RevenueIntelligence({ snapshot }: Props) {
  const { revLine, revFill, marginLine, lastPt } = buildSVG();

  return (
    <div className="panel p-3.5">
      <div className="panel-title">REVENUE INTELLIGENCE — 12W</div>

      {/* Chart */}
      <svg viewBox="0 0 300 100" preserveAspectRatio="none" className="w-full h-[120px] mb-1">
        <defs>
          <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="rgba(0,255,65,0.3)" />
            <stop offset="100%" stopColor="rgba(0,255,65,0)" />
          </linearGradient>
        </defs>
        <line x1="0" y1="25" x2="300" y2="25" stroke="rgba(0,255,65,0.08)" strokeWidth="0.5" />
        <line x1="0" y1="50" x2="300" y2="50" stroke="rgba(0,255,65,0.08)" strokeWidth="0.5" />
        <line x1="0" y1="75" x2="300" y2="75" stroke="rgba(0,255,65,0.08)" strokeWidth="0.5" />
        <path d={revFill} fill="url(#revGrad)" opacity="0.8" />
        <path d={revLine} fill="none" stroke="#00ff41" strokeWidth="1.5" strokeLinejoin="round" />
        <path d={marginLine} fill="none" stroke="#00d4ff" strokeWidth="1" strokeDasharray="3,2" strokeLinejoin="round" />
        <circle cx={lastPt[0]} cy={lastPt[1]} r="2.5" fill="#00ff41" style={{ filter: "drop-shadow(0 0 3px #00ff41)" }} />
      </svg>

      <div className="flex justify-between text-[8px] text-muted tracking-[1px] mb-2">
        {WEEKS.map((w, i) => <span key={i}>{w}</span>)}
      </div>

      {/* Revenue stats */}
      {snapshot && (
        <div className="grid grid-cols-2 gap-1.5 mb-3">
          {[
            ["TOTAL REV", `$${(snapshot.total_revenue_usd / 1000).toFixed(0)}K`],
            ["MARGIN", `$${(snapshot.total_margin_usd / 1000).toFixed(0)}K`],
            ["AVG DEAL", `$${(snapshot.avg_deal_value_usd / 1000).toFixed(0)}K`],
            ["MARGIN %", `${snapshot.avg_margin_pct.toFixed(1)}%`],
          ].map(([label, val]) => (
            <div key={label} className="bg-[rgba(0,255,65,0.02)] border border-border p-1.5">
              <div className="text-[7px] text-muted tracking-[1px]">{label}</div>
              <div className="font-display font-bold text-[14px] text-green leading-tight">{val}</div>
            </div>
          ))}
        </div>
      )}

      {/* Category bars */}
      <div className="panel-title mb-1.5">TOP CATEGORIES</div>
      <div className="flex gap-2 items-end h-[60px] border-b border-border pb-1">
        {CATEGORIES.map(({ name, height, color }) => (
          <div key={name} className="flex flex-col items-center flex-1 h-full justify-end gap-0.5">
            <div className={`w-full ${color}`} style={{ height: `${height}px` }} />
            <span className="text-[7px] text-muted truncate w-full text-center">{name}</span>
          </div>
        ))}
      </div>

      {snapshot?.top_categories && (
        <div className="mt-2 flex flex-wrap gap-1">
          {snapshot.top_categories.slice(0, 3).map((cat) => (
            <span key={cat} className="text-[7px] px-1.5 py-0.5 border border-border text-cyan tracking-[1px]">
              {cat.toUpperCase()}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
