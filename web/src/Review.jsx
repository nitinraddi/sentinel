import React from 'react';

const share = n => n == null ? 'Unavailable' : (n * 100).toFixed(2) + '%';
const flag = b => b ? 'Yes' : 'No';

export default function Review({ detection, selected, choose }) {
  const r = detection.review?.[selected];
  if (!r) return <p className="panel empty">Combined estimates unavailable for this recording.</p>;
  const { power, timing } = detection;
  const gate = power.gates[selected];
  return <section className="panel combined">
    <div className="panel-head"><h2>Region {r.region} · net {selected}</h2><span className="tag">{r.type}</span></div>
    <p className="why">{r.why}</p>
    <div className="signals">
      <div><h3>Trigger rarity</h3><strong>{r.minority_probability.toPrecision(4)}</strong>
        <p>Minority probability · {r.method}</p><p>Rarity gain {r.gain_bits.toFixed(2)} bits</p></div>
      <div><h3>Power</h3><strong>{share(r.region_share)}</strong>
        <p>Region share · relative model</p><p>Dormant but powered · {flag(r.dormant)}</p>
        <p>Outlier score {r.power_outlier.toFixed(2)}</p></div>
      <div><h3>Timing</h3><strong>{r.slack?.toFixed(2) ?? 'No output path'}</strong>
        <p>Slack · relative units</p><p>Region delay {r.region_delay.toFixed(2)} · outlier {flag(r.timing_outlier)}</p>
        <p>Rare input at output · {flag(r.rare_at_output)}</p><p>Unusual region delay · {flag(r.unusual_delay)}</p></div>
      <div><h3>Logic structure</h3><strong>{r.cone} upstream nets</strong>
        <p>{r.reachable_outputs} reachable outputs</p><p>Functional influence {r.functional_influence}</p>
        <p>Region members · {r.members.join(', ')}</p></div>
    </div>
    <div className="panel-head"><h2>Power by region</h2><span className="muted">Relative-unit model from the netlist. Not a measurement of a physical chip.</span></div>
    <div className="table-scroll"><table>
      <thead><tr><th>Region</th><th>Dynamic share</th><th>Leakage share</th><th>Dormant but powered</th><th>Review reason</th></tr></thead>
      <tbody>{power.regions.map((row,i) => {
        const net = detection.regions[i].nets[0];
        return <tr key={net} className={i + 1 === r.region ? 'selected-row' : ''}>
          <td><button className="net-button" onClick={() => choose(net)}>Region {i+1}</button></td>
          <td>{share(row.dynamic_share)}</td><td>{share(row.leakage_share)}</td><td>{flag(row.dormant)}</td>
          <td>{detection.review[net].why}</td></tr>;
      })}</tbody>
    </table></div>
    <p className="empty muted">Net {selected} toggle fraction · {gate.toggle.toPrecision(4)} sampled, {gate.expected.toPrecision(4)} {gate.expected_method}.
      {' '}{power.disagreements.includes(selected) && 'Estimates disagree. '}{power.disagreements.length} gates exceed the difference tolerance.
      {' '}Critical delay {timing.critical_delay.toFixed(2)} relative units · {timing.near_paths} near-critical paths.</p>
  </section>;
}
