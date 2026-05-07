function StatCard({ label, value, helper }) {
  return (
    <div className="card p-5 transition hover:-translate-y-0.5 hover:shadow-lg">
      <p className="text-sm font-medium text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
      <p className="mt-1 text-xs text-slate-500">{helper}</p>
    </div>
  );
}

export default function SnapshotCards({ selectedMix }) {
  return (
    <section>
      <div className="mb-4">
        <h3 className="text-xl font-semibold text-slate-900">Recommended Mix Snapshot</h3>
        <p className="text-sm text-slate-600">
          Current AI-recommended feasible mix based on your active strategy and constraints.
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <StatCard label="Strength" value={`${selectedMix.strength.toFixed(1)} MPa`} helper={`Mix ID: ${selectedMix.id}`} />
        <StatCard label="CO2" value={`${selectedMix.co2} kg/m3`} helper="Lower is better for sustainability" />
        <StatCard label="Cost" value={`$${selectedMix.cost.toFixed(2)}`} helper="Estimated material cost per m3" />
      </div>
    </section>
  );
}
