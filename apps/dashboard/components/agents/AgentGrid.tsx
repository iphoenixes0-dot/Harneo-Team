"use client";

const AGENTS = [
  {
    name: "DEAL COMMANDER",
    role: "PIPELINE ORCHESTRATOR",
    icon: "⚡",
    status: "active" as const,
    tasks: 12,
    action: "Routing qualified leads · monitoring high-value negotiations",
  },
  {
    name: "DEMAND SCOUT",
    role: "SIGNAL DETECTOR",
    icon: "🔍",
    status: "active" as const,
    tasks: 8,
    action: "Scanning 14 RFQ portals · 3 high-urgency leads detected",
  },
  {
    name: "QUALIFICATION",
    role: "LEAD GATEKEEPER",
    icon: "🎯",
    status: "active" as const,
    tasks: 5,
    action: "Processing batch of 11 leads · 7 advancing to pipeline",
  },
  {
    name: "SUPPLIER MATCHER",
    role: "MATCHMAKING AI",
    icon: "🔗",
    status: "active" as const,
    tasks: 4,
    action: "94pt match confirmed · checking qty feasibility",
  },
  {
    name: "NEGOTIATION",
    role: "AI CLOSER",
    icon: "💬",
    status: "active" as const,
    tasks: 3,
    action: "Anchored at $2.18/unit · scarcity trigger applied",
  },
  {
    name: "DEAL EXECUTOR",
    role: "FULFILMENT ENGINE",
    icon: "📋",
    status: "active" as const,
    tasks: 6,
    action: "$412K proposal sent · awaiting PO confirmation",
  },
  {
    name: "REVENUE ANALYST",
    role: "INTELLIGENCE ENGINE",
    icon: "📊",
    status: "idle" as const,
    tasks: 2,
    action: "Last report: conversion +2.3pp · 3 stalled deals flagged",
  },
];

export function AgentGrid() {
  return (
    <div className="grid grid-cols-7 gap-2">
      {AGENTS.map((agent) => (
        <AgentCard key={agent.name} {...agent} />
      ))}
    </div>
  );
}

function AgentCard({
  name,
  role,
  icon,
  status,
  tasks,
  action,
}: (typeof AGENTS)[number]) {
  const isActive = status === "active";
  return (
    <div
      className={`panel p-2.5 relative overflow-hidden transition-all duration-300 hover:border-[rgba(0,212,255,0.35)]
        ${isActive ? "border-[rgba(0,255,65,0.25)]" : ""}
      `}
    >
      {isActive && (
        <div className="absolute inset-0 bg-gradient-to-br from-[rgba(0,255,65,0.04)] to-transparent pointer-events-none" />
      )}
      <div className="flex justify-between items-start mb-2">
        <div className="w-7 h-7 border border-border flex items-center justify-center text-[13px] bg-[rgba(0,255,65,0.04)] flex-shrink-0">
          {icon}
        </div>
        <span
          className={`font-display text-[8px] tracking-[2px] px-1.5 py-0.5 font-bold
            ${
              isActive
                ? "text-green bg-[rgba(0,255,65,0.1)] border border-[rgba(0,255,65,0.3)] animate-status-pulse"
                : "text-muted border border-border"
            }
          `}
        >
          {status.toUpperCase()}
        </span>
      </div>
      <div className="font-display font-bold text-[11px] text-[#c8ffd4] tracking-[1px] mb-0.5 leading-tight">
        {name}
      </div>
      <div className="text-[8px] text-cyan-dim tracking-[1px] uppercase mb-1.5">{role}</div>
      <div className={`font-display font-bold text-[14px] mt-1 ${isActive ? "text-green" : "text-muted"}`}>
        {tasks}
      </div>
      <div className="text-[8px] text-muted leading-[1.4] border-t border-border pt-1.5 mt-1 tracking-[0.5px]">
        {action}
      </div>
    </div>
  );
}
