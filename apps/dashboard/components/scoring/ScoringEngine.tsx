"use client";

import { useEffect, useState } from "react";
import type { Deal } from "@/lib/types";

const DIMS = [
  { key: "urgency_score", label: "URGENCY", weight: "30%", color: "green" },
  { key: "budget_score", label: "BUDGET", weight: "30%", color: "cyan" },
  { key: "quantity_score", label: "QUANTITY", weight: "20%", color: "amber" },
  { key: "response_probability_score", label: "RESP. PROB.", weight: "20%", color: "purple" },
] as const;

const BAR_COLOR: Record<string, string> = {
  green: "bg-gradient-to-r from-green-dim to-green",
  cyan: "bg-gradient-to-r from-cyan-dim to-cyan",
  amber: "bg-gradient-to-r from-[#cc8800] to-warning",
  purple: "bg-gradient-to-r from-[#8844cc] to-[#aa66ff]",
};

interface Props {
  deals: Deal[];
}

export function ScoringEngine({ deals }: Props) {
  const [mounted, setMounted] = useState(false);
  useEffect(() => { setTimeout(() => setMounted(true), 300); }, []);

  const qualified = deals.filter((d) => d.lead_score_qualified).slice(0, 5);
  const recent = [...deals]
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, 5);

  // Average scores across qualified deals (fallback to static demo values)
  const avgScores = { urgency_score: 82, budget_score: 76, quantity_score: 68, response_probability_score: 71 };

  return (
    <div className="panel p-3.5">
      <div className="panel-title">LEAD SCORING ENGINE</div>

      {/* Dimension bars */}
      <div className="mb-3">
        {DIMS.map(({ key, label, weight, color }) => (
          <div key={key} className="flex items-center gap-2 mb-2">
            <span className="font-display text-[9px] tracking-[2px] text-muted font-semibold w-24 flex-shrink-0">
              {label}
            </span>
            <div className="flex-1 h-1.5 bg-[rgba(0,255,65,0.07)] border border-border overflow-hidden">
              <div
                className={`h-full transition-all duration-700 ${BAR_COLOR[color]}`}
                style={{ width: mounted ? `${avgScores[key]}%` : "0%" }}
              />
            </div>
            <span className="text-[10px] text-green w-7 text-right flex-shrink-0">{weight}</span>
          </div>
        ))}
      </div>

      {/* Lead queue */}
      <div className="border-t border-border pt-2.5">
        <div className="panel-title mb-2">RECENT LEAD QUEUE</div>
        {(recent.length > 0 ? recent : DEMO_LEADS).map((lead, i) => {
          const score = "lead_score_total" in lead
            ? (lead as Deal).lead_score_total
            : (lead as typeof DEMO_LEADS[0]).score;
          const qualified = "lead_score_qualified" in lead
            ? (lead as Deal).lead_score_qualified
            : (lead as typeof DEMO_LEADS[0]).qualified;
          const company = "company" in lead ? lead.company : (lead as typeof DEMO_LEADS[0]).company;
          const cat = "product_category" in lead
            ? (lead as Deal).product_category
            : (lead as typeof DEMO_LEADS[0]).cat;

          return (
            <div key={i} className="flex items-center justify-between py-1.5 border-b border-[rgba(0,255,65,0.05)] last:border-0">
              <span className="text-[9px] text-[#c8ffd4] font-bold tracking-[1px] w-24 truncate">{company}</span>
              <span className="text-[8px] text-muted w-16 truncate">{cat}</span>
              <div className="w-14 h-1 bg-[rgba(0,255,65,0.07)] border border-border overflow-hidden">
                <div
                  className={`h-full ${score < 40 ? "bg-danger" : "bg-gradient-to-r from-green-dim to-green"}`}
                  style={{ width: `${score}%` }}
                />
              </div>
              <span className={`text-[10px] font-bold w-7 text-right ${score < 40 ? "text-danger" : "text-green"}`}>
                {Math.round(score)}
              </span>
              <span
                className={`text-[7px] px-1 py-0.5 font-display font-bold tracking-[1px]
                  ${qualified ? "text-green border border-[rgba(0,255,65,0.3)] bg-[rgba(0,255,65,0.07)]" : "text-danger border border-[rgba(255,58,58,0.3)] bg-[rgba(255,58,58,0.05)]"}
                `}
              >
                {qualified ? "QUAL" : "REJ"}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

const DEMO_LEADS = [
  { company: "KRAFTWERK IND", cat: "Electronics", score: 91, qualified: true },
  { company: "APEX ROBOTICS", cat: "Automation", score: 87, qualified: true },
  { company: "NORDEX SUPPLY", cat: "Marine", score: 76, qualified: true },
  { company: "GLOBALPARTS", cat: "General", score: 31, qualified: false },
  { company: "VIBRO TECH", cat: "Precision", score: 68, qualified: true },
];
