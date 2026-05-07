import { useEffect, useMemo, useState } from "react";
import TopNav from "./components/TopNav";
import HeroCard from "./components/HeroCard";
import SnapshotCards from "./components/SnapshotCards";
import ConstraintForm from "./components/ConstraintForm";
import ResultsTable from "./components/ResultsTable";
import ChartsPanel from "./components/ChartsPanel";
import { mixData } from "./data";

const defaultConstraints = {
  minStrength: 40,
  maxCo2: 260,
  maxCost: 95,
  strategy: "Balanced",
};

function rankRowsByStrategy(rows, strategy) {
  const ranked = [...rows];
  if (strategy === "Lowest CO2") {
    ranked.sort((a, b) => a.co2 - b.co2);
  } else if (strategy === "Lowest cost") {
    ranked.sort((a, b) => a.cost - b.cost);
  } else if (strategy === "Highest strength") {
    ranked.sort((a, b) => b.strength - a.strength);
  } else {
    ranked.sort((a, b) => {
      const scoreA = 0.45 * a.strength - 0.3 * a.co2 - 0.25 * a.cost;
      const scoreB = 0.45 * b.strength - 0.3 * b.co2 - 0.25 * b.cost;
      return scoreB - scoreA;
    });
  }
  return ranked.map((row, idx) => ({ ...row, rank: idx + 1 }));
}

export default function App() {
  const [constraints, setConstraints] = useState(defaultConstraints);
  const [rows, setRows] = useState(mixData);
  const [selectedMix, setSelectedMix] = useState(mixData[0]);

  const feasibleRows = useMemo(
    () =>
      rows.filter(
        (row) =>
          row.strength >= constraints.minStrength &&
          row.co2 <= constraints.maxCo2 &&
          row.cost <= constraints.maxCost
      ),
    [rows, constraints]
  );

  const recommendMix = () => {
    const filtered = feasibleRows.length > 0 ? feasibleRows : rows;
    const ranked = rankRowsByStrategy(filtered, constraints.strategy);
    setRows(ranked);
    setSelectedMix(ranked[0]);
  };

  const resetConstraints = () => {
    setConstraints(defaultConstraints);
    const resetRows = rankRowsByStrategy(mixData, "Balanced");
    setRows(resetRows);
    setSelectedMix(resetRows[0]);
  };

  useEffect(() => {
    const revealNodes = document.querySelectorAll(".reveal");
    if (revealNodes.length === 0) {
      return undefined;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
          } else {
            entry.target.classList.remove("is-visible");
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -2% 0px" }
    );

    revealNodes.forEach((node, index) => {
      node.style.setProperty("--reveal-delay", `${Math.min(index * 70, 360)}ms`);
      observer.observe(node);
    });

    return () => observer.disconnect();
  }, []);

  return (
    <div className="app-shell min-h-screen bg-slate-50">
      <div className="ambient ambient-one" aria-hidden="true" />
      <div className="ambient ambient-two" aria-hidden="true" />
      <TopNav />
      <main className="mx-auto flex w-full max-w-7xl flex-col gap-6 px-4 py-6 sm:px-6 lg:px-8">
        <HeroCard />
        <div className="reveal">
          <ConstraintForm
            constraints={constraints}
            setConstraints={setConstraints}
            onReset={resetConstraints}
            onRecommend={recommendMix}
          />
        </div>
        <div className="reveal">
          <SnapshotCards selectedMix={selectedMix} />
        </div>
        <div className="reveal">
          <ResultsTable rows={rows} selectedMixId={selectedMix.id} onSelectRow={setSelectedMix} />
        </div>
        <div className="reveal">
          <ChartsPanel mixes={rows} selectedMix={selectedMix} />
        </div>
      </main>
    </div>
  );
}
