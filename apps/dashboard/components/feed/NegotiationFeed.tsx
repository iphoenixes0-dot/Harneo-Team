"use client";

import { format } from "date-fns";
import type { FeedEvent } from "@/lib/types";

const DOT_COLOR: Record<string, string> = {
  deal_created: "bg-green shadow-[0_0_6px_#00ff41]",
  stage_changed: "bg-cyan shadow-[0_0_6px_#00d4ff]",
  proposal_sent: "bg-warning shadow-[0_0_6px_#ffaa00]",
  closed_won: "bg-green shadow-[0_0_6px_#00ff41]",
  closed_lost: "bg-danger shadow-[0_0_6px_#ff3a3a]",
  default: "bg-cyan shadow-[0_0_6px_#00d4ff]",
};

const TAG_STYLE: Record<string, string> = {
  NEGOTIATE: "text-cyan border border-[rgba(0,212,255,0.3)] bg-[rgba(0,212,255,0.06)]",
  QUALIFIED: "text-green border border-[rgba(0,255,65,0.3)] bg-[rgba(0,255,65,0.06)]",
  ROUTE: "text-green border border-[rgba(0,255,65,0.3)] bg-[rgba(0,255,65,0.06)]",
  PROPOSAL: "text-warning border border-[rgba(255,170,0,0.3)] bg-[rgba(255,170,0,0.06)]",
  LEAD: "text-cyan border border-[rgba(0,212,255,0.3)] bg-[rgba(0,212,255,0.06)]",
  "CLOSED WON": "text-green border border-[rgba(0,255,65,0.3)] bg-[rgba(0,255,65,0.06)]",
  MATCH: "text-green border border-[rgba(0,255,65,0.3)] bg-[rgba(0,255,65,0.06)]",
  REJECTED: "text-danger border border-[rgba(255,58,58,0.3)] bg-[rgba(255,58,58,0.06)]",
  INTEL: "text-cyan border border-[rgba(0,212,255,0.3)] bg-[rgba(0,212,255,0.06)]",
};

function tagFromEventType(et: string): string {
  const map: Record<string, string> = {
    deal_created: "NEW DEAL",
    stage_changed: "STAGE",
    closed_won: "CLOSED WON",
    closed_lost: "CLOSED LOST",
    proposal_sent: "PROPOSAL",
  };
  return map[et] ?? et.toUpperCase().replace("_", " ");
}

interface Props {
  events: FeedEvent[];
}

const DEMO_EVENTS: FeedEvent[] = [
  { type: "deal_event", event_type: "negotiate", actor: "NEGOTIATION-AGENT", detail: "Anchored Kraftwerk at $2.18/unit. 72h validity pressure applied.", ts: new Date().toISOString() },
  { type: "deal_event", event_type: "stage_changed", actor: "QUALIFICATION-AGENT", detail: "EUROCHEM AG scored 84/100. Advancing to qualified.", ts: new Date(Date.now() - 90000).toISOString() },
  { type: "deal_event", event_type: "route", actor: "DEAL-COMMANDER", detail: "Routing 3 high-score leads to supplier-matcher. Avg score 78.4.", ts: new Date(Date.now() - 180000).toISOString() },
  { type: "deal_event", event_type: "proposal_sent", actor: "DEAL-EXECUTOR", detail: "Proposal sent to Apex Robotics. $412,000 / 21.4% margin. Valid 7 days.", ts: new Date(Date.now() - 270000).toISOString() },
  { type: "deal_event", event_type: "deal_created", actor: "DEMAND-SCOUT", detail: "Urgent RFQ detected: Servo motors ASAP. Budget $400K+. rfq-portal.eu", ts: new Date(Date.now() - 360000).toISOString() },
  { type: "deal_event", event_type: "closed_won", actor: "DEAL-EXECUTOR", detail: "CLOSED WON — Nordex Supply Marine Fittings. Revenue $221,000.", ts: new Date(Date.now() - 450000).toISOString() },
];

export function NegotiationFeed({ events }: Props) {
  const display = events.length > 0 ? events : DEMO_EVENTS;

  return (
    <div className="panel p-3.5 overflow-hidden">
      <div className="panel-title">LIVE NEGOTIATION FEED</div>
      <div className="flex flex-col">
        {display.slice(0, 8).map((ev, i) => {
          const ts = new Date(ev.ts);
          const timeStr = isNaN(ts.getTime()) ? "??:??:??" : format(ts, "HH:mm:ss");
          const dotClass = DOT_COLOR[ev.event_type ?? "default"] ?? DOT_COLOR.default;
          const tag = tagFromEventType(ev.event_type ?? "");
          const tagClass = TAG_STYLE[tag] ?? TAG_STYLE.INTEL;

          return (
            <div
              key={i}
              className="flex gap-2 py-1.5 border-b border-[rgba(0,255,65,0.05)] last:border-0 animate-feed-slide"
              style={{ animationDelay: `${i * 0.06}s`, opacity: 0 }}
            >
              <span className="text-[8px] text-muted tracking-[1px] w-12 flex-shrink-0 pt-px">{timeStr}</span>
              <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 mt-1 ${dotClass}`} />
              <div className="flex-1 min-w-0">
                <div className="font-display font-bold text-[9px] text-cyan tracking-[1px] mb-0.5">{ev.actor}</div>
                <div className="text-[8px] text-muted leading-[1.4] tracking-[0.5px]">{ev.detail}</div>
              </div>
              <span className={`text-[7px] px-1 py-0.5 font-display font-bold tracking-[1px] flex-shrink-0 self-start mt-0.5 ${tagClass}`}>
                {tag}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
