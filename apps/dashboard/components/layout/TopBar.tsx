"use client";

import { useEffect, useState } from "react";

const NAV_ITEMS = ["DASHBOARD", "PIPELINE", "AGENTS", "REVENUE", "CONFIG"];

export function TopBar() {
  const [time, setTime] = useState("");
  const [date, setDate] = useState("");
  const [active, setActive] = useState("DASHBOARD");

  useEffect(() => {
    const tick = () => {
      const now = new Date();
      setTime(now.toTimeString().slice(0, 8));
      const offset = -now.getTimezoneOffset() / 60;
      setDate(`${now.toDateString().toUpperCase()} · UTC${offset >= 0 ? "+" : ""}${offset}`);
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <header className="sticky top-0 z-50 flex items-center justify-between px-4 py-3 border-b border-[rgba(0,255,65,0.4)] bg-gradient-to-b from-[rgba(0,255,65,0.04)] to-transparent backdrop-blur-md">
      {/* Brand */}
      <div className="flex flex-col gap-0.5">
        <div className="font-display font-bold text-[26px] tracking-[6px] text-green animate-glitch leading-none">
          HARNEO <span className="text-cyan">NEXUS</span> PRIME
        </div>
        <div className="font-display text-[11px] tracking-[5px] text-muted font-normal">
          AUTONOMOUS B2B BROKERAGE OPERATING SYSTEM · v2.4.1
        </div>
      </div>

      {/* Nav + status */}
      <div className="flex items-center gap-6">
        <nav className="flex gap-1">
          {NAV_ITEMS.map((item) => (
            <button
              key={item}
              onClick={() => setActive(item)}
              className={`px-3 py-1 font-display text-[11px] tracking-[2px] font-semibold border transition-all duration-200 ${
                active === item
                  ? "text-green border-border bg-green-glow"
                  : "text-muted border-transparent hover:text-green hover:border-border hover:bg-green-glow"
              }`}
            >
              {item}
            </button>
          ))}
        </nav>
        <div className="flex items-center gap-1.5 px-3.5 py-1.5 border border-green-dim bg-[rgba(0,255,65,0.06)] font-display text-[12px] font-semibold tracking-[2px] text-green">
          <span className="w-1.5 h-1.5 rounded-full bg-green shadow-green animate-pulse-dot" />
          SYSTEM ONLINE
        </div>
      </div>

      {/* Clock */}
      <div className="flex flex-col items-end gap-0.5">
        <div className="font-mono text-[22px] text-cyan tracking-[3px]" style={{ textShadow: "0 0 15px #00d4ff" }}>
          {time || "--:--:--"}
        </div>
        <div className="text-[10px] text-muted tracking-[2px]">{date}</div>
      </div>
    </header>
  );
}
