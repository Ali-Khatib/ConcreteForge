import { useState } from "react";

export default function TopNav() {
  const tabs = ["Overview", "Methodology", "Help"];
  const [openTab, setOpenTab] = useState(null);

  const popupText = {
    Overview:
      "Think of this as your dashboard home. You set your rules, then EcoMix AI shows the best concrete options.",
    Methodology:
      "We evaluate every candidate mix against your hard constraints first (strength, CO2, and cost), then rank only feasible options using your selected objective. Balanced uses a weighted score across performance, emissions, and budget, while other modes prioritize a single metric for clearer trade-off decisions.",
    Help:
      "Step 1: set limits. Step 2: click Recommend Mix. Step 3: click any row to see details in charts.",
  };

  return (
    <header className="sticky top-0 z-10 border-b border-emerald-100/80 bg-white/78 backdrop-blur-xl">
      <div className="mx-auto flex w-full max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <div>
          <p className="text-lg font-bold text-slate-900">EcoMix AI</p>
          <p className="text-xs text-slate-500">Sustainable Concrete Optimization</p>
        </div>
        <nav className="relative flex items-center gap-2">
          {tabs.map((tab) => (
            <button
              key={tab}
              className={openTab === tab ? "btn-primary" : "btn-secondary"}
              onClick={() => setOpenTab((prev) => (prev === tab ? null : tab))}
            >
              {tab}
            </button>
          ))}
          {openTab && (
            <div className="absolute right-0 top-12 w-80 rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-700 shadow-soft">
              <p className="font-semibold text-slate-900">{openTab}</p>
              <p className="mt-1 leading-6">{popupText[openTab]}</p>
            </div>
          )}
        </nav>
      </div>
    </header>
  );
}
