import React, { useEffect, useRef } from 'react';
import cytoscape from 'cytoscape';

const style = [
  { selector: 'node', style: { width: 31, height: 31, label: 'data(net)', 'font-family': 'IBM Plex Mono, monospace',
    'font-size': 10, color: '#ebf1f8', 'background-color': '#445c73', 'border-width': 1, 'border-color': '#728ba6',
    'text-valign': 'center', 'text-halign': 'center' } },
  { selector: '.flagged', style: { 'background-color': '#c8d8fb', 'border-color': '#e0eaff', color: '#17283c', 'font-weight': 700 } },
  { selector: '.input', style: { shape: 'round-rectangle', 'background-color': '#26323e', 'border-color': '#8a9bb0' } },
  { selector: '.active', style: { 'border-color': '#f5d28b', 'border-width': 4, 'z-index': 2 } },
  { selector: 'edge', style: { width: 1.4, 'line-color': '#7490a7', 'target-arrow-color': '#7490a7',
    'target-arrow-shape': 'triangle', 'curve-style': 'bezier', 'arrow-scale': .75 } },
];

export default function GateGraph({ graph, selected, onSelect }) {
  const host = useRef(null);
  const instance = useRef(null);
  const select = useRef(onSelect);
  select.current = onSelect;

  useEffect(() => {
    if (!host.current || !graph.nodes.length) return undefined;
    const ids = new Map(graph.nodes.map(({ id }, index) => [id, `node-${index}`]));
    const elements = [
      ...graph.nodes.map((node) => ({ data: { ...node, id: ids.get(node.id), net: node.id }, classes: node.kind })),
      ...graph.edges.map((edge, index) => ({ data: { id: `edge-${index}`, source: ids.get(edge.source), target: ids.get(edge.target) } })),
    ];
    const cy = cytoscape({
      container: host.current, elements, style, minZoom: .15, maxZoom: 2.8,
      layout: { name: 'breadthfirst', directed: true, fit: true, padding: 28 },
    });
    cy.on('tap', 'node.flagged', (event) => select.current(event.target.data('net')));
    instance.current = cy;
    return () => { cy.destroy(); instance.current = null; };
  }, [graph]);

  useEffect(() => {
    instance.current?.nodes().forEach((node) => node.toggleClass('active', node.data('net') === selected));
  }, [graph, selected]);

  return (
    <section className="panel graph-panel" aria-labelledby="graph-title">
      <div className="panel-head"><h2 id="graph-title">Shortlisted subgraph</h2>
        <button className="quiet small" onClick={() => instance.current?.fit(undefined, 28)}>Fit view</button>
      </div>
      <div className="graph" ref={host} aria-label="Graph of shortlisted gates and their immediate neighbors" role="img" />
      <div className="graph-key"><span><i className="key flagged" />Shortlisted gate</span><span><i className="key context" />Context gate</span><span><i className="key input" />Primary input</span></div>
      {graph.omitted_neighbors > 0 && <p className="muted graph-note">{graph.omitted_neighbors} additional context nets omitted.</p>}
    </section>
  );
}
