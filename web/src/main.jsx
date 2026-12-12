import React, { Suspense, lazy, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import '@fontsource-variable/instrument-sans/wght.css';
import '@fontsource/ibm-plex-mono/latin-400.css';
import './style.css';

const GateGraph = lazy(() => import('./GateGraph.jsx'));

async function request(path, body) {
  const options = { signal: AbortSignal.timeout(20000) };
  if (body) Object.assign(options, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'The request could not be completed.');
  return data;
}

const analyse = (name) => request('/api/analyse', { circuit_id: name });
const formatNumber = (value) => new Intl.NumberFormat().format(value);
const formatProbability = (entry) => {
  if (entry.value !== null) return Number(entry.value.toPrecision(5)).toString();
  return entry.unobserved_value === 0 ? `above about 1 − 1/${entry.n_samples}` : `below about 1/${entry.n_samples}`;
};
const formatBits = (entries) => Object.entries(entries ?? {}).map(([net, bit]) => `${net}=${bit}`).join(', ');

function ProbabilityRow({ title, entry }) {
  return <div className="probability-row"><span>{title}</span><strong>{formatProbability(entry)}</strong><span className="tag">{entry.method}</span></div>;
}

function Inspector({ gate }) {
  if (!gate) return <section className="panel inspector"><h2>Gate details</h2><p className="muted">Select a gate from the ranking.</p></section>;
  const f = gate.features;
  return (
    <section className="panel inspector" aria-labelledby="inspector-title">
      <div className="panel-head"><h2 id="inspector-title">Gate details</h2><span className="tag">{f.gate_type}</span></div>
      <div className="detail-title"><span>Net <b>{gate.net}</b></span><span className="score">{gate.score.toFixed(3)} <small>score</small></span></div>
      <ul className="explanations">{gate.reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
      <h3>Signal probability</h3>
      <ProbabilityRow title="P(1)" entry={f.probability} />
      <ProbabilityRow title="Cross-check" entry={f.sampled_probability} />
      <p className="muted compact">Zero hits indicate a rough sampling resolution of about 1/N for the unseen state.</p>
      <dl className="facts">
        <div><dt>Fan-in / fan-out</dt><dd>{f.fan_in} / {f.fan_out}</dd></div>
        <div><dt>Upstream nets</dt><dd>{f.cone_size}</dd></div>
        <div><dt>Reachable outputs</dt><dd>{f.reachable_outputs}</dd></div>
        <div><dt>Nearest output</dt><dd>{f.distance_to_output ?? 'Unreachable'}</dd></div>
      </dl>
    </section>
  );
}

function Ranking({ ranked, selected, choose }) {
  return <section className="panel" aria-labelledby="ranking-title">
    <div className="panel-head"><h2 id="ranking-title">Ranked gates</h2><span className="muted">Review priority</span></div>
    <div className="table-scroll"><table>
      <thead><tr><th>Gate</th><th>Type</th><th>Score</th><th>Probability</th><th>First reason</th></tr></thead>
      <tbody>{ranked.map((gate) => <tr key={gate.net} className={gate.net === selected ? 'selected-row' : ''}>
        <td><button className="net-button" onClick={() => choose(gate.net)} aria-pressed={gate.net === selected}>{gate.net}</button></td>
        <td>{gate.features.gate_type}</td><td className="numeric">{gate.score.toFixed(3)}</td>
        <td><span className="tag">{gate.features.probability.method}</span></td><td>{gate.reasons[0]}</td>
      </tr>)}</tbody>
    </table></div>
  </section>;
}

function Evidence({ evidence }) {
  return <section className="panel" aria-labelledby="evidence-title">
    <div className="panel-head"><h2 id="evidence-title" tabIndex={-1}>Verification evidence</h2><span className="tag">Explicit vectors</span></div>
    {!evidence ? <p className="muted empty">No saved verification suite for this circuit.</p> : <div className="table-scroll"><table>
      <thead><tr><th>Input case</th><th>Vector</th><th>Expected outputs</th><th>Scalar outputs</th><th>Packed outputs</th><th>Status</th></tr></thead>
      <tbody>{evidence.cases.map((row) => <tr key={row.case_id}>
        <td>{row.case_id}</td><td className="numeric">{formatBits(row.inputs)}</td>
        <td className="numeric">{formatBits(row.expected_outputs) || 'Observation'}</td><td className="numeric">{formatBits(row.scalar_outputs)}</td>
        <td className="numeric">{formatBits(row.packed_outputs)}</td><td><span className="tag">{row.status.replaceAll('_', ' ')}</span></td>
      </tr>)}</tbody>
    </table></div>}
  </section>;
}

function Metric({ title, value }) {
  return <div className="metric"><dt>{title}</dt><dd>{value}</dd></div>;
}

function Analysis({ review, selected, choose, openResults }) {
  if (!review) return null;
  const ranked = review.detection.flagged;
  return <>
    <div className="review-deck">
      <button className="deck-link deck-results" onClick={openResults}>
        <span>Benchmark evaluation</span><span aria-hidden="true">↗</span>
      </button>
      <a className="deck-link deck-evidence" href="#evidence-title">
        <span>Vector evidence</span><span aria-hidden="true">↓</span>
      </a>
      <div className="deck-front">
        <div className="analysis-grid">
          <Suspense fallback={<p className="panel empty muted" role="status">Loading subgraph…</p>}>
            <GateGraph graph={review.graph} selected={selected} onSelect={choose} />
          </Suspense>
          <Inspector gate={ranked.find(({ net }) => net === selected)} />
        </div>
        <dl className="metrics" aria-label="Analysis summary">
          <Metric title="Gates screened" value={formatNumber(review.detection.gates_examined)} />
          <Metric title="Exact estimates" value={formatNumber(review.detection.probability_methods.exact)} />
          <Metric title="Propagated estimates" value={formatNumber(review.detection.probability_methods.propagated)} />
          <Metric title="Shortlisted gates" value={formatNumber(ranked.length)} />
        </dl>
      </div>
    </div>
    <Ranking ranked={ranked} selected={selected} choose={choose} />
    <Evidence evidence={review.evidence} />
  </>;
}

const resultLabels = {
  rules: 'Rules', rarity: 'Rarity only', random: 'Seeded random', rules_without_rarity: 'Rules without direct rarity',
  rules_without_rarity_gain: 'Rules without rarity gain', rules_without_output_proximity: 'Rules without output proximity',
};

function ExternalDetection({ methods }) {
  const rules = methods.rules.external_detection;
  if (!rules) return null;
  const kValues = Object.keys(rules.top_k.by_k ?? {});
  const formatMetric = (value) => value === null ? 'Undefined' : `${(value * 100).toFixed(1)}%`;
  return <section className="panel">
    <div className="panel-head"><h2>Independent gate-level detection</h2></div>
    {!kValues.length ? <p className="empty muted">No confirmed positive gates in the supplied cases.</p> : <>
      <p className="empty muted">{formatNumber(rules.top_k.eligible_cases)} eligible cases · {formatNumber(rules.node_metrics.adjudicated_gates)} adjudicated gates · {formatNumber(rules.node_metrics.unknown_gates_excluded)} unknown gates excluded from node metrics</p>
      <div className="table-scroll"><table>
        <thead><tr><th>Method</th>{kValues.map((k) => <th key={k}>Top {k}</th>)}<th>Precision</th><th>Recall</th><th>F1</th><th>Average precision</th></tr></thead>
        <tbody>{Object.entries(methods).map(([method, { external_detection: result }]) => <tr key={method}>
          <td>{resultLabels[method]}</td>
          {kValues.map((k) => <td key={k}>{result.top_k.by_k[k].hits} / {result.top_k.eligible_cases}</td>)}
          {['precision', 'recall', 'f1'].map((metric) => <td key={metric}>{formatMetric(result.node_metrics[metric].value)}</td>)}
          <td>{formatMetric(result.node_metrics.average_precision)}</td>
        </tr>)}</tbody>
      </table></div>
    </>}
  </section>;
}

function Results({ results }) {
  if (!results) return <p className="muted" role="status">Loading saved measurements…</p>;
  const { evaluation, scalability } = results;
  return <>
    <section className="panel">
      <div className="panel-head"><h2>Held-out clean alarms</h2></div>
      {evaluation ? <>
        <div className="table-scroll"><table>
          <thead><tr><th>Method</th><th>Clean circuits with an alarm</th><th>Mean gates flagged</th><th>Cutoff at score ceiling</th></tr></thead>
          <tbody>{Object.entries(evaluation.methods).map(([method, row]) => <tr key={method}><td>{resultLabels[method]}</td>
            <td>{row.clean_summary.alarmed_circuits} / {row.clean_summary.circuits}</td>
            <td>{row.clean_summary.mean_flags_per_circuit.toFixed(2)}</td><td>{row.circuits_at_score_ceiling}</td></tr>)}</tbody>
        </table></div>
        <figure><img src="/api/figures/clean-false-alarms" alt="Clean circuit alarm rates and grouped bootstrap intervals" /></figure>
      </> : <p className="empty muted">No evaluation results saved.</p>}
    </section>
    {evaluation && <ExternalDetection methods={evaluation.methods} />}
    <section className="panel"><div className="panel-head"><h2>Scalability</h2></div>
      {scalability ? <>
        <p className="empty muted">Recorded {new Date(scalability.measured_at).toLocaleString()} · {formatNumber(scalability.config.vector_count)} vectors per sampling workload</p>
        <figure><img src="/api/figures/scalability" alt="Wall time and peak tracked allocation against clean circuit size" /></figure>
      </> : <p className="empty muted">No scalability results saved.</p>}
    </section>
    {evaluation && <section className="panel limits"><h2>Unmeasured results</h2><ul>{Object.entries(evaluation.not_run).map(([key, reason]) => <li key={key}>{reason}</li>)}</ul></section>}
  </>;
}

function Limitations() {
  return <section className="panel limits"><h2>Limitations</h2><ul>
    <li>The analysis covers combinational digital gate-level netlists. Sequential behavior, analog circuits, physical chips, and side channels are outside this scope.</li>
    <li>A shortlist describes review priorities. Rare behavior and structural paths occur in clean designs.</li>
    <li>Probabilities assume independent, uniformly distributed primary inputs. Treat propagated values as approximate, especially when logic shares inputs.</li>
    <li>Verification evidence covers the supplied vectors and asserted primary outputs.</li>
    <li>Clean alarm measurements quantify review noise. Confirmed-positive detection performance and supervised comparisons remain unmeasured.</li>
  </ul></section>;
}

function App() {
  const [page, setPage] = useState('Analysis');
  const [circuits, setCircuits] = useState([]);
  const [mode, setMode] = useState('live');
  const [cache, setCache] = useState(null);
  const [results, setResults] = useState(null);
  const [circuit, setCircuit] = useState('c17');
  const [review, setReview] = useState(null);
  const [selected, setSelected] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');

  function showReview(record) {
    setReview(record);
    setSelected(record.detection.flagged[0]?.net ?? null);
  }

  useEffect(() => {
    request('/api/circuits').then(setCircuits).catch((failure) => setError(failure.message));
    analyse('c17').then(showReview).catch((failure) => setError(failure.message)).finally(() => setBusy(false));
    request('/api/results').then(setResults).catch((failure) => setError(failure.message));
  }, []);

  async function runReview(name = circuit, source = mode) {
    setBusy(true);
    setError('');
    try {
      if (source === 'cached') {
        const recorded = cache ?? await request('/api/cache');
        setCache(recorded);
        const next = recorded.reviews[name] ? name : Object.keys(recorded.reviews)[0];
        setCircuit(next);
        showReview(recorded.reviews[next]);
      } else {
        showReview(await analyse(name));
      }
      setMode(source);
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  function openPage(name) {
    setPage(name);
    window.scrollTo(0, 0);
  }

  const choices = mode === 'cached' ? circuits.filter(({ id }) => cache?.reviews[id]) : circuits;
  return <>
    <header className="masthead">
      <div className="brand"><span className="brand-mark" aria-hidden="true" />Sentinel</div>
      <nav className="dock" aria-label="Review views">{['Analysis', 'Results', 'Limitations'].map((name) => <button key={name} className="nav-link"
        aria-current={page === name ? 'page' : undefined} onClick={() => openPage(name)}>{name}</button>)}</nav>
    </header>
    <main className="layout">
      <div className="page-head"><h1>{page === 'Analysis' ? 'Circuit investigation' : page === 'Results' ? 'Evaluation results' : 'Review scope'}</h1>
        {page === 'Analysis' && <p>Gate-level review of clean benchmarks</p>}
      </div>
      {error && <p role="alert" className="error">{error}</p>}
      {page === 'Analysis' && <>
        <section className="controls" aria-label="Analysis controls">
          <div className="control-field"><label htmlFor="circuit-select">Circuit</label><select id="circuit-select" value={circuit} disabled={busy} onChange={(event) => setCircuit(event.target.value)}>
            {choices.map(({ id, gates }) => <option value={id} key={id}>{id} · {formatNumber(gates)} gates</option>)}
          </select></div>
          <div className="control-field"><label htmlFor="mode-select">Mode</label><select id="mode-select" value={mode} disabled={busy} onChange={(event) => runReview(circuit, event.target.value)}>
            <option value="live">Live analysis</option><option value="cached">Cached replay</option>
          </select></div>
          <button className="primary" disabled={busy || !choices.length} onClick={() => runReview()}>{busy ? 'Working…' : mode === 'cached' ? 'Replay circuit' : 'Run analysis'}</button>
          <span className="control-status" role="status">{busy ? 'Loading review' : review ? `Showing ${review.circuit.id}` : ''}
            {!busy && mode === 'cached' && cache && <small>Recorded {new Date(cache.recorded_at).toLocaleString()}</small>}
          </span>
        </section>
        <Analysis review={review} selected={selected} choose={setSelected} openResults={() => openPage('Results')} />
      </>}
      {page === 'Results' && <Results results={results} />}
      {page === 'Limitations' && <Limitations />}
    </main>
  </>;
}

createRoot(document.getElementById('root')).render(<App />);
