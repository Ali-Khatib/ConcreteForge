import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const PIE_COLORS = ["#16a34a", "#15803d", "#22c55e", "#4ade80", "#86efac", "#166534", "#65a30d"];

function ChartCard({ title, children }) {
  return (
    <div className="card p-5">
      <h4 className="mb-4 text-base font-semibold text-slate-900">{title}</h4>
      <div className="h-72">{children}</div>
    </div>
  );
}

export default function ChartsPanel({ mixes, selectedMix }) {
  const compositionData = [
    { name: "Cement", value: selectedMix.cement },
    { name: "Slag", value: selectedMix.slag },
    { name: "Fly Ash", value: selectedMix.flyAsh },
    { name: "Water", value: selectedMix.water },
    { name: "Superplasticizer", value: selectedMix.superplasticizer },
    { name: "Coarse Agg.", value: selectedMix.coarse },
    { name: "Fine Agg.", value: selectedMix.fine },
  ];

  return (
    <section className="space-y-4">
      <ChartCard title={`Composition Breakdown for Selected Mix (${selectedMix.id})`}>
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={compositionData} dataKey="value" nameKey="name" innerRadius={58} outerRadius={92} paddingAngle={2}>
              {compositionData.map((entry, index) => (
                <Cell key={`cell-${entry.name}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
              ))}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      </ChartCard>

      <div className="grid gap-4 lg:grid-cols-2">
        <ChartCard title="CO2 vs Cost Tradeoff">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ top: 10, right: 15, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="co2" name="CO2" unit=" kg/m3" />
              <YAxis dataKey="cost" name="Cost" unit=" $" />
              <Tooltip cursor={{ strokeDasharray: "3 3" }} />
              <Scatter name="Mixes" data={mixes} fill="#16a34a" />
            </ScatterChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Strength Comparison">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={mixes} margin={{ top: 10, right: 15, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="id" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="strength" fill="#15803d" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>
    </section>
  );
}
