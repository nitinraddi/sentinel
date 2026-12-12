import React, { Suspense, lazy, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import '@fontsource-variable/instrument-sans/wght.css';
import '@fontsource/ibm-plex-mono/latin-400.css';
import Review from './Review.jsx';
import LayerResults from './LayerResults.jsx';
import './style.css';
import './theme.css';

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
    {!evidence?.cases?.length ? <p className="muted empty">No saved verification suite for this circuit.</p> : <div className="table-scroll"><table>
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

function CircuitPreview({ review }) {
  const graph = review?.graph;
  const nodes = graph?.nodes ?? [];
  const edges = graph?.edges ?? [];
  const positions = new Map(nodes.map((node, i) => [node.id, {
    x: 24 + ((i * 73) % 90), y: 18 + ((i * 47) % 64),
  }]));
  return <svg className="preview-circuit" viewBox="0 0 140 100" role="img" aria-label="Subgraph from the current circuit review">
    <defs><linearGradient id="wire" x1="0" x2="1"><stop stopColor="#ff6446"/><stop offset="1" stopColor="#f5ba68"/></linearGradient></defs>
    {edges.slice(0, 90).map((edge, i) => {
      const a = positions.get(edge.source), b = positions.get(edge.target);
      return a && b ? <path key={i} d={`M${a.x} ${a.y} L${b.x} ${b.y}`} /> : null;
    })}
    {nodes.map((node) => {
      const p = positions.get(node.id);
      const flagged = node.kind === 'flagged';
      return <circle key={node.id} cx={p.x} cy={p.y} r={flagged ? 2.5 : 1.5} className={flagged ? 'preview-flagged' : ''} />;
    })}
    <path className="preview-scan" d="M0 50H140" />
  </svg>;
}

function Gallery({ review, results, onAnalysis, onResults, onLimitations }) {
  const [filter, setFilter] = useState('All');
  const cards = [
    { id: 'circuit', type: 'Analysis', title: `${review.circuit.id} / Circuit map`, note: 'Shortlist and neighbours', action: onAnalysis, preview: <CircuitPreview review={review} />, size: 'wide' },
    { id: 'ranking', type: 'Analysis', title: 'Rarity screening', note: `${formatNumber(review?.detection.gates_examined ?? 0)} gates examined`, action: onAnalysis, preview: <div className="preview-bars" aria-label="Ranked gate score visualization">{(review?.detection.flagged ?? []).slice(0, 12).map((gate, i) => <i key={gate.net} style={{ '--bar': `${gate.score * 100}%`, '--i': i }} />)}</div>, size: 'normal' },
    { id: 'clean', type: 'Evidence', title: 'Clean circuit calibration', note: results?.evaluation ? `${results.evaluation.methods.rules.clean_summary.circuits} clean circuits · saved evaluation` : 'Saved benchmark evaluation', action: onResults, preview: <div className="preview-stats"><b>{results?.evaluation ? `${results.evaluation.methods.rules.clean_summary.alarmed_circuits}/${results.evaluation.methods.rules.clean_summary.circuits}` : '—'}</b><span>clean circuits alarmed</span></div>, size: 'normal' },
    { id: 'limits', type: 'Notes', title: 'Scope & limitations', note: 'Where the screening ends', action: onLimitations, preview: <div className="preview-copy"><span>GATE LEVEL</span><b>Combinational<br/>logic review</b><small>Pre-silicon · passive analysis</small></div>, size: 'wide' },
  ].filter((card) => filter === 'All' || card.type === filter);
  return <section className="gallery" aria-label="SENTINEL work archive">
    <div className="gallery-tools"><div className="filter-set" aria-label="Filter projects">
      {['All', 'Analysis', 'Evidence', 'Notes'].map((name) => <button key={name} className={`filter-button ${filter === name ? 'active' : ''}`} aria-pressed={filter === name} onClick={() => setFilter(name)}>{name}</button>)}
    </div><span className="gallery-count">{String(cards.length).padStart(2, '0')} / {String(4).padStart(2, '0')} PROJECTS</span></div>
    <div className="project-grid" key={filter}>
      {cards.map((card, i) => <button key={card.id} className={`project-card ${card.size}`} style={{ '--i': i }} onClick={card.action}>
        <span className={`project-visual visual-${card.id}`}>{card.preview}<span className="visual-index">0{i + 1}</span><span className="project-arrow" aria-hidden="true">↗</span></span>
        <span className="project-caption"><span><b>{card.title}</b><small>{card.note}</small></span><span className="project-kind">{card.type}</span></span>
      </button>)}
    </div>
  </section>;
}

class PanelBoundary extends React.Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    return this.state.failed ? <p className="panel empty" role="alert">{this.props.title} unavailable. Reload to try again.</p> : this.props.children;
  }
}

function Analysis({ review, selected, choose, openResults }) {
  if (!review) return <p className="panel empty">No review available. Run analysis or choose cached replay.</p>;
  if (!review.detection.flagged.length) return <><p className="panel empty">No gates shortlisted.</p><Evidence evidence={review.evidence} /></>;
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
          <PanelBoundary title="Graph"><Suspense fallback={<p className="panel empty muted" role="status">Loading subgraph…</p>}>
            <GateGraph graph={review.graph} selected={selected} onSelect={choose} />
          </Suspense></PanelBoundary>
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
    <PanelBoundary title="Region review"><Review detection={review.detection} selected={selected} choose={choose} /></PanelBoundary>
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

function Figure({ src, alt }) {
  const [state, setState] = useState('loading');
  return <figure>
    {state === 'loading' && <p role="status">Loading chart…</p>}
    {state === 'failed' ? <p role="alert">Chart unavailable. {alt}</p> :
      <img src={src} alt={alt} onLoad={() => setState('ready')} onError={() => setState('failed')} />}
  </figure>;
}

function Results({ results }) {
  if (!results) return <p className="muted" role="status">Loading saved measurements…</p>;
  const { evaluation, scalability, synthetic } = results;
  const syntheticMetrics = (entry) => entry?.all_cases;
  const syntheticRate = (metric) => {
    if (metric?.value == null) return 'Undefined';
    const interval = metric.interval_95
      ? ` (${(metric.interval_95[0] * 100).toFixed(1)}–${(metric.interval_95[1] * 100).toFixed(1)}%)`
      : '';
    return `${(metric.value * 100).toFixed(1)}%${interval}`;
  };
  const syntheticTopK = (metric) => {
    if (!metric) return '—';
    const interval = metric.interval_95
      ? ` (${(metric.interval_95[0] * 100).toFixed(1)}–${(metric.interval_95[1] * 100).toFixed(1)}%)`
      : '';
    return `${metric.hits} / ${synthetic?.summary?.cases ?? metric.eligible_cases}${interval}`;
  };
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
        <Figure src="/api/figures/clean-false-alarms" alt="Clean circuit alarm rates and grouped bootstrap intervals" />
      </> : <p className="empty muted">No evaluation results saved.</p>}
    </section>
    {evaluation && <ExternalDetection methods={evaluation.methods} />}
    {!synthetic && <p className="panel empty">No saved synthetic evaluation.</p>}
    {synthetic && <section className="panel">
      <div className="panel-head"><h2>Supplementary synthetic fixtures</h2><span className="tag">Not independent cases</span></div>
      <p className="empty muted">The evaluator checks separate labels. The detector sees only the circuit and its settings. The simple textbook pattern does not estimate performance on real Trojans. See results/SYNTHETIC_REPORT.md for per-case details and rarity bins.</p>
      <div className="table-scroll"><table>
        <thead><tr><th>Method</th><th>Top 5</th><th>Top 10</th><th>Top 20</th><th>Threshold precision</th><th>Threshold recall</th><th>Threshold F1</th><th>Average precision</th></tr></thead>
        <tbody>{Object.entries(synthetic.methods ?? {}).map(([method, result]) => {
          const metrics = syntheticMetrics(result);
          const topK = metrics?.top_k?.by_k ?? {};
          const nodes = metrics?.node_metrics;
          return <tr key={method}>
            <td>{resultLabels[method] ?? method}</td>
            {[5, 10, 20].map((k) => <td key={k}>{syntheticTopK(topK[String(k)])}</td>)}
            <td>{syntheticRate(nodes?.precision)}</td>
            <td>{syntheticRate(nodes?.recall)}</td>
            <td>{syntheticRate(nodes?.f1)}</td>
            <td>{nodes?.average_precision == null ? 'Undefined' : nodes.average_precision.toFixed(3)}</td>
          </tr>;
        })}</tbody>
      </table></div>
      <p className="muted empty">{synthetic.summary?.cases ?? 0} fixtures across {synthetic.summary?.equivalence_groups?.length ?? 0} base groups. Top-K intervals resample whole groups; threshold recall uses clean-only calibration.</p>
    </section>}
    <LayerResults data={results.layers} />
    <section className="panel"><div className="panel-head"><h2>Scalability</h2></div>
      {scalability ? <>
        <p className="empty muted">Recorded {new Date(scalability.measured_at).toLocaleString()} · {formatNumber(scalability.config.vector_count)} vectors per sampling workload</p>
        <Figure src="/api/figures/scalability" alt="Wall time and peak tracked allocation against clean circuit size" />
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
    <li>Power and delay estimates use assumed relative units. Physical power and timing are unmeasured.</li>
    <li>Verification evidence covers the supplied vectors and asserted primary outputs.</li>
    <li>Synthetic fixture metrics are exploratory and do not establish performance on real Trojans. Independent gate-labeled cases and supervised comparisons remain unavailable.</li>
  </ul></section>;
}

function App() {
  const [page, setPage] = useState('Analysis');
  const [circuits, setCircuits] = useState([]);
  const [mode, setMode] = useState('live');
  const [cache, setCache] = useState(null);
  const [resultError, setResultError] = useState('');
  const [catalogError, setCatalogError] = useState('');
  const [results, setResults] = useState(null);
  const [circuit, setCircuit] = useState('c17');
  const [review, setReview] = useState(null);
  const [selected, setSelected] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState('');
  const [online, setOnline] = useState(navigator.onLine);
  const [clock, setClock] = useState('');
  const [infoOpen, setInfoOpen] = useState(false);

  function showReview(record) {
    setReview(record);
    setSelected(record.detection.flagged[0]?.net ?? null);
  }

  useEffect(() => {
    request('/api/circuits').then(rows => { setCircuits(rows); if (!rows.length) setCatalogError('Circuit catalog is empty.'); }).catch((failure) => setCatalogError(failure.message));
    analyse('c17').then(showReview).catch(async (failure) => {
      await runReview('c17', 'cached', failure.message);
    }).finally(() => setBusy(false));
    request('/api/results').then(setResults).catch((failure) => setResultError(failure.message));
    const updateClock = () => setClock(new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date()));
    updateClock();
    const timer = window.setInterval(updateClock, 30000);
    const onlineOn = () => setOnline(true), onlineOff = () => setOnline(false);
    window.addEventListener('online', onlineOn); window.addEventListener('offline', onlineOff);
    const progress = () => document.documentElement.style.setProperty('--scroll-progress', `${window.scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight) * 100}%`);
    window.addEventListener('scroll', progress, { passive: true }); progress();
    return () => { clearInterval(timer); window.removeEventListener('online', onlineOn); window.removeEventListener('offline', onlineOff); window.removeEventListener('scroll', progress); };
  }, []);

  async function runReview(name = circuit, source = mode, fallback = null) {
    setBusy(true);
    setReview(null);
    setCircuit(name);
    setError('');
    try {
      if (source === 'cached') {
        const recorded = cache ?? await request('/api/cache');
        setCache(recorded);
        const next = recorded.reviews[name] ? name : Object.keys(recorded.reviews)[0];
        if (!next) throw new Error('No recordings available.');
        setCircuit(next);
        showReview(recorded.reviews[next]);
      } else {
        showReview(await analyse(name));
      }
      setMode(source);
      if (fallback) setError('Live analysis unavailable. Showing a saved review. ' + fallback);
    } catch (failure) {
      setError([fallback, failure.message].filter(Boolean).join(" "));
    } finally {
      setBusy(false);
    }
  }

  function openPage(name) {
    setPage(name);
    setInfoOpen(false);
    window.scrollTo(0, 0);
  }

  const choices = mode === 'cached' ? circuits.filter(({ id }) => cache?.reviews[id]) : circuits;
  return <>
    <header className="masthead">
      <a className="brand" href="#top" onClick={(event) => { event.preventDefault(); openPage('Analysis'); }}><span className="brand-mark" aria-hidden="true">S</span><span>SENTINEL</span></a>
      <nav className="top-nav" aria-label="Review views"><button className="nav-link" aria-current={page === 'Analysis' ? 'page' : undefined} onClick={() => openPage('Analysis')}>Work</button><button className="nav-link" aria-current={page === 'Results' ? 'page' : undefined} onClick={() => openPage('Results')}>Results</button><button className={`nav-link ${infoOpen ? 'is-open' : ''}`} aria-expanded={infoOpen} onClick={() => setInfoOpen(!infoOpen)}>Info <span aria-hidden="true">{infoOpen ? '−' : '+'}</span></button></nav>
      <div className="mast-status"><span className={`online-dot ${online ? '' : 'offline'}`} />{online ? 'CONNECTED' : 'OFFLINE'}<i />{clock} IST</div>
    </header>
    <div className="scroll-line" aria-hidden="true" />
    <div className="ticker" aria-label="SENTINEL combinational netlist review"><div className="ticker-track"><span>PRE-SILICON SCREENING</span><b>✳</b><span>COMBINATIONAL NETLIST REVIEW</span><b>✳</b><span>RARE SIGNALS / STRUCTURAL CONTEXT</span><b>✳</b><span aria-hidden="true">PRE-SILICON SCREENING</span><b aria-hidden="true">✳</b><span aria-hidden="true">COMBINATIONAL NETLIST REVIEW</span><b aria-hidden="true">✳</b></div></div>
    {infoOpen && <aside className="info-panel" id="info-panel"><button aria-label="Close information" onClick={() => setInfoOpen(false)}>×</button><span>ABOUT THIS PROJECT</span><p>SENTINEL screens gate-level netlists for rare signals and structural patterns, then ranks gates for human review.</p><small>Passive analysis · no labels used by the detector</small></aside>}
    <main className="layout" id="top">
      {catalogError && <p role="alert" className="error">Circuit list unavailable. {catalogError}</p>}
      {page === 'Analysis' && error && <p role="alert" className="error">{error}</p>}
      {page === 'Analysis' && <div className="work-layout">
        <aside className="work-rail"><span className="eyebrow">SENTINEL / WORK</span><h1>Work</h1><p className="rail-description">Gate-level screening for rare, structurally unusual signals.</p>
          <div className="rail-divider"/><p className="rail-label">CURRENT REVIEW</p>
          <section className="controls" aria-label="Analysis controls">
          <div className="control-field"><label htmlFor="circuit-select">Circuit</label><select id="circuit-select" value={circuit} disabled={busy} onChange={(event) => runReview(event.target.value)}>
            {choices.map(({ id, gates }) => <option value={id} key={id}>{id} · {formatNumber(gates)} gates</option>)}
          </select></div>
          <div className="control-field"><label htmlFor="mode-select">Mode</label><select id="mode-select" value={mode} disabled={busy} onChange={(event) => runReview(circuit, event.target.value)}>
            <option value="live">Live analysis</option><option value="cached">Cached replay</option>
          </select></div>
          <button className="primary" disabled={busy || !choices.length} onClick={() => runReview()}>{busy ? 'Working…' : mode === 'cached' ? 'Replay circuit' : 'Run analysis'}<span aria-hidden="true">↗</span></button>
          <span className="control-status" role="status"><i className={busy ? 'pulse' : ''}/>{busy ? 'Loading review' : review ? `Showing ${review.circuit.id}` : ''}
            {!busy && mode === 'cached' && cache && <small>Recorded {new Date(cache.recorded_at).toLocaleString()}</small>}
          </span>
        </section>
        <div className="rail-foot"><span>SCREENING / 01</span><span>ISCAS’85 · CLEAN SUITE</span></div>
        </aside>
        <div className="work-main">
          {busy ? <p className="panel empty" role="status">Loading {circuit} review…</p> : review && <Gallery review={review} results={results} onAnalysis={() => document.getElementById('live-review')?.scrollIntoView({ behavior: 'smooth' })} onResults={() => openPage('Results')} onLimitations={() => openPage('Limitations')} />}
          <section className="live-review" id="live-review"><div className="section-heading"><div><span className="eyebrow">01 / CIRCUIT REVIEW</span><h2>{review ? `${review.circuit.id} · gate investigation` : 'Circuit investigation'}</h2></div><span className={`live-tag ${busy ? 'working' : ''}`}><i/> {busy ? 'ANALYSING' : mode.toUpperCase()}</span></div>
            {!busy && <Analysis review={review} selected={selected} choose={setSelected} openResults={() => openPage('Results')} />}
          </section>
        </div>
      </div>}
      {page === 'Results' && <section className="secondary-page"><div className="page-head"><span className="eyebrow">SENTINEL / MEASUREMENTS</span><h1>Results</h1><p>Clean ISCAS’85 benchmarks plus a supplementary synthetic fixture set.</p></div>{resultError ? <p role="alert" className="error">Saved measurements unavailable. {resultError}</p> : <PanelBoundary title="Saved results"><Results results={results} /></PanelBoundary>}</section>}
      {page === 'Limitations' && <section className="secondary-page"><div className="page-head"><span className="eyebrow">SENTINEL / SCOPE</span><h1>Review scope</h1><p>What the current screening can and cannot establish.</p></div><Limitations /></section>}
      <footer className="site-footer">Screening aid. Not a proof of malicious intent. No independent Trojan benchmark has been evaluated.</footer>
    </main>
  </>;
}

createRoot(document.getElementById('root')).render(<App />);
