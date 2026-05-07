export default function ResultsTable({ rows, selectedMixId, onSelectRow }) {
  return (
    <section className="card p-6">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-lg font-semibold text-slate-900">Optimization Results</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-slate-100 text-slate-600">
            <tr>
              <th className="rounded-l-xl px-3 py-2">Rank</th>
              <th className="px-3 py-2">Mix ID</th>
              <th className="px-3 py-2">Predicted Strength</th>
              <th className="px-3 py-2">CO2</th>
              <th className="px-3 py-2">Cost</th>
              <th className="rounded-r-xl px-3 py-2">Priority</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr
                key={row.id}
                onClick={() => onSelectRow(row)}
                className={`cursor-pointer border-b border-slate-100 transition hover:bg-brand-50 ${
                  selectedMixId === row.id ? "bg-brand-50" : "bg-white"
                }`}
              >
                <td className="px-3 py-3">{row.rank}</td>
                <td className="px-3 py-3 font-semibold text-slate-800">{row.id}</td>
                <td className="px-3 py-3">{row.strength.toFixed(1)} MPa</td>
                <td className="px-3 py-3">{row.co2} kg/m3</td>
                <td className="px-3 py-3">${row.cost.toFixed(2)}</td>
                <td className="px-3 py-3">{row.strategyTag}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
