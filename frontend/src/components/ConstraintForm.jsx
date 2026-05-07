import { useState } from "react";
import { strategyOptions } from "../data";

const LIMITS = {
  minStrength: { min: 20, max: 80, label: "Strength limit: 20 to 80 MPa" },
  maxCo2: { min: 180, max: 320, label: "CO2 limit: 180 to 320 kg/m3" },
  maxCost: { min: 60, max: 130, label: "Cost limit: $60 to $130 per m3" },
};

const STRATEGY_DEFINITIONS = {
  "Lowest CO2": "Minimizes embodied carbon emissions (kg/m3).",
  "Lowest cost": "Minimizes estimated material cost ($/m3).",
  "Highest strength": "Maximizes predicted compressive strength (MPa).",
  Balanced: "Optimizes a weighted trade-off of strength, CO2, and cost.",
};

export default function ConstraintForm({ constraints, setConstraints, onReset, onRecommend }) {
  const [openLimit, setOpenLimit] = useState(null);

  const clamp = (value, min, max) => Math.min(Math.max(value, min), max);

  const update = (key, value) => {
    if (key in LIMITS) {
      const { min, max } = LIMITS[key];
      const safeValue = clamp(Number(value) || min, min, max);
      setConstraints((prev) => ({ ...prev, [key]: safeValue }));
      return;
    }
    setConstraints((prev) => ({ ...prev, [key]: value }));
  };

  return (
    <section className="card p-6">
      <h3 className="text-lg font-semibold text-slate-900">Constraint Inputs</h3>
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <label className="relative text-sm text-slate-700">
          <span className="flex items-center gap-2">
            Minimum compressive strength (MPa)
            <button
              type="button"
              className="neon-button rounded-md border border-slate-300 px-2 py-0.5 text-xs"
              onClick={() => setOpenLimit((prev) => (prev === "minStrength" ? null : "minStrength"))}
            >
              Limit
            </button>
          </span>
          {openLimit === "minStrength" && (
            <div className="absolute left-0 top-6 z-10 w-56 rounded-lg border border-slate-200 bg-white p-2 text-xs text-slate-600 shadow-soft">
              {LIMITS.minStrength.label}
            </div>
          )}
          <input
            aria-label="Minimum compressive strength"
            type="number"
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-brand-500"
            value={constraints.minStrength}
            min={LIMITS.minStrength.min}
            max={LIMITS.minStrength.max}
            onChange={(e) => update("minStrength", Number(e.target.value))}
          />
        </label>
        <label className="relative text-sm text-slate-700">
          <span className="flex items-center gap-2">
            Carbon ceiling (kg/m3)
            <button
              type="button"
              className="neon-button rounded-md border border-slate-300 px-2 py-0.5 text-xs"
              onClick={() => setOpenLimit((prev) => (prev === "maxCo2" ? null : "maxCo2"))}
            >
              Limit
            </button>
          </span>
          {openLimit === "maxCo2" && (
            <div className="absolute left-0 top-6 z-10 w-56 rounded-lg border border-slate-200 bg-white p-2 text-xs text-slate-600 shadow-soft">
              {LIMITS.maxCo2.label}
            </div>
          )}
          <input
            aria-label="Carbon ceiling"
            type="number"
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-brand-500"
            value={constraints.maxCo2}
            min={LIMITS.maxCo2.min}
            max={LIMITS.maxCo2.max}
            onChange={(e) => update("maxCo2", Number(e.target.value))}
          />
        </label>
        <label className="relative text-sm text-slate-700">
          <span className="flex items-center gap-2">
            Budget limit ($/m3)
            <button
              type="button"
              className="neon-button rounded-md border border-slate-300 px-2 py-0.5 text-xs"
              onClick={() => setOpenLimit((prev) => (prev === "maxCost" ? null : "maxCost"))}
            >
              Limit
            </button>
          </span>
          {openLimit === "maxCost" && (
            <div className="absolute left-0 top-6 z-10 w-56 rounded-lg border border-slate-200 bg-white p-2 text-xs text-slate-600 shadow-soft">
              {LIMITS.maxCost.label}
            </div>
          )}
          <input
            aria-label="Budget limit"
            type="number"
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-brand-500"
            value={constraints.maxCost}
            min={LIMITS.maxCost.min}
            max={LIMITS.maxCost.max}
            onChange={(e) => update("maxCost", Number(e.target.value))}
          />
        </label>
        <label className="text-sm text-slate-700">
          Optimization strategy
          <select
            aria-label="Optimization strategy"
            className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 outline-none focus:border-brand-500"
            value={constraints.strategy}
            onChange={(e) => update("strategy", e.target.value)}
          >
            {strategyOptions.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <p className="mt-2 text-xs leading-5 text-slate-600">
            {STRATEGY_DEFINITIONS[constraints.strategy]}
          </p>
        </label>
      </div>
      <div className="mt-5 flex flex-wrap gap-3">
        <button className="btn-secondary" onClick={onReset}>Reset Constraints</button>
        <button className="btn-primary" onClick={onRecommend}>Recommend Mix</button>
      </div>
    </section>
  );
}
