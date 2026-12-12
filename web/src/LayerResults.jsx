import React from 'react';

export default function LayerResults({ data }) {
  if (!data?.methods?.combined) return <p className="panel empty">No saved power and timing comparison.</p>;
  const methods = Object.entries(data.methods);
  const hits = (row, k) => row.top_k.by_k[k].hits + ' / ' + row.top_k.eligible_cases;
  const baseline = data.methods.rules.synthetic;
  const combined = data.methods.combined.synthetic;
  return <section className="panel">
    <div className="panel-head"><h2>Power and timing comparison</h2><span className="tag">Synthetic · not independent cases</span></div>
    <p className="empty">Top 10 includes an added gate in {hits(baseline, 10)} cases with rules and {hits(combined, 10)} with both layers.
      {' '}These small samples cannot establish an improvement on real attacks. Each “without” row removes one term.</p>
    <div className="table-scroll"><table>
      <thead><tr><th>Ranking</th><th>Clean alarms</th><th>Top 5</th><th>Top 10</th><th>Top 20</th><th>Average precision</th></tr></thead>
      <tbody>{methods.map(([key, row]) => {
        const summary = row.clean.clean_summary;
        return <tr key={key}><td>{key.replaceAll('_', ' ')}</td><td>{summary.alarmed_circuits} / {summary.circuits}</td>
          {[5, 10, 20].map(k => <td key={k}>{hits(row.synthetic, k)}</td>)}
          <td>{row.synthetic.node_metrics.average_precision?.toFixed(5) ?? 'Undefined'}</td></tr>;
      })}</tbody>
    </table></div>
    <details className="empty"><summary>{data.comparison_label}</summary>
      <p className="muted empty">Relative-unit model from the netlist. Not a measurement of a physical chip.
        Changes are against each clean base. Clean ranges span shortlisted regions of different sizes.</p>
      <div className="table-scroll"><table>
        <thead><tr><th>Fixture</th><th>Power change</th><th>Clean power range</th><th>Critical delay change</th><th>Planted delay</th><th>Clean delay range</th><th>Output arrival changes</th></tr></thead>
        <tbody>{data.comparison.map(row => <tr key={row.case}><td>{row.case}</td>
          {[row.power_delta.total, row.clean_power_range, row.critical_change, row.planted_delay, row.clean_delay_range].map((v,i) => <td key={i}>{v.toFixed(3)}</td>)}
          <td>{Object.entries(row.output_changes).map(([id,v]) => id + ' (' + v.toFixed(2) + ')').join(', ')}</td></tr>)}</tbody>
      </table></div>
    </details>
  </section>;
}
