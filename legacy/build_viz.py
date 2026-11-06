"""Precompute every persona x question trace and write build/index.html (self-contained, Cytoscape from CDN)."""
import json
from ask import ONTO, PERSONAS, QUESTIONS, ask, rel_id
from ingest import FACT_TABLES, LEVELS, load, rank, root_arg

ACTOR = {"A": "Stage A, parse: deterministic code (poc/ingest.py)",
         "B": "Stage B, LLM extraction: simulated, the rows are given in extraction/facts.json",
         "C": "Stage C, clearance split: deterministic code (poc/ingest.py)",
         "D": "Stage D, Auto-Ontology compile: emulated, ontology.json is hand-written in its shape"}
LINKS = {"topic_id": "topics", "owner_id": "people", "raised_by": "people", "meeting_id": "meetings"}


def rel_label(r):
    return f"{r['from'].split('.')[1]} → {r['to'].split('.')[1]}"


def schema_elements():
    els = [{"data": {"id": f"intent:{i['name']}", "label": f"intent: {i['name']}", "layer": "intent"}} for i in ONTO["intents"]]
    for t in ONTO["terms"]:
        els += [{"data": {"id": f"term:{t['name']}", "label": t["name"], "layer": "term"}},
                {"data": {"id": f"map:{t['name']}", "source": f"term:{t['name']}", "target": f"table:{t['maps_to']}", "label": "maps_to"}}]
    for a in ONTO["attributes"]:
        els += [{"data": {"id": f"attr:{a['name']}", "label": f"attr: {a['name']}", "layer": "attr"}},
                {"data": {"id": f"amap:{a['name']}", "source": f"attr:{a['name']}", "target": f"table:{a['applies_to']}", "label": a["sql"]}}]
    els += [{"data": {"id": f"table:{t}", "label": t, "layer": "table"}} for t in ONTO["tables"]]
    els += [{"data": {"id": f"rel:{rel_id(r)}", "source": f"table:{r['from'].split('.')[0]}", "target": f"table:{r['to'].split('.')[0]}",
                      "label": rel_label(r)}} for r in ONTO["relationships"]]
    els += [{"data": {"id": f"db:{lvl}", "label": f"{lvl}.sqlite", "layer": "db"}} for lvl in LEVELS]
    return els


def ingest_trace(doc, chunks, facts):
    """Replay of how one document becomes rows, precomputed from the real corpus and facts.json."""
    did, els, steps = doc["doc_id"], {}, []

    def node(id, label, layer):
        els[id] = {"data": {"id": id, "label": label, "layer": layer}}
        return id

    def edge(id, src, tgt, label):
        els[id] = {"data": {"id": id, "source": src, "target": tgt, "label": label}}
        return id

    def step(stage, title, what, why, nodes=(), edges=(), **extra):
        steps.append({"step": len(steps) + 1, "title": f"{stage}. {title}", "actor": ACTOR[stage], "what": what, "why": why,
                      "nodes": list(nodes), "edges": list(edges), **extra})

    def entity(table, key):
        r = next(x for x in facts[table] if x[TABLE_KEY[table]] == key)
        n = node(f"row:{key}", f"{key} {r.get('name') or r.get('title')}", "entity")
        return [n, f"table:{table}"], [edge(f"inst:{key}", n, f"table:{table}", "row of")]

    TABLE_KEY = {"topics": "topic_id", "people": "person_id", "meetings": "meeting_id"}
    dn = node(f"doc:{did}", f"{did} {doc['title']}", "doc")
    step("A", "Parse front matter",
         f"Read the YAML front matter of {did}: a {doc['doc_type']} dated {doc['date']}, classified {doc['classification']}.",
         "The classification set here is inherited by every chunk, and decides which clearance databases get the document.",
         [dn, "table:documents"], [edge(f"inst:{did}", dn, "table:documents", "row of")],
         matches=[{"field": k, "value": v} for k, v in doc.items()])
    cs = [c for c in chunks if c["doc_id"] == did]
    step("A", "Split into chunks",
         f"Split the body on '## [Sxx]' headings into {len(cs)} chunks; each inherits classification {doc['classification']}.",
         "Chunks are the unit of evidence. Every extracted fact points to one, and FTS5 indexes them for keyword search.",
         [dn, "table:chunks", *(node(f"chunk:{c['chunk_id']}", f"{c['chunk_id']} {c['heading']}", "chunk") for c in cs)],
         [edge(f"in:{c['chunk_id']}", f"chunk:{c['chunk_id']}", dn, "in doc") for c in cs],
         matches=[{"chunk_id": c["chunk_id"], "heading": c["heading"], "classification": c["classification"], "chars": len(c["body"])} for c in cs])

    mine = [(t, f) for c in cs for t in FACT_TABLES for f in facts[t] if f["source_chunk"] == c["chunk_id"]]
    all_ns, all_es = set(), set()
    for c in cs:
        here = [(t, f) for t, f in mine if f["source_chunk"] == c["chunk_id"]]
        if not here:
            continue
        cn, ns, es = f"chunk:{c['chunk_id']}", [f"chunk:{c['chunk_id']}"], []
        for t, f in here:
            fid = f[FACT_TABLES[t]]
            ns += [node(f"row:{fid}", f"{fid} {f[ONTO['tables'][t]['label']]}", "fact"), f"table:{t}"]
            es += [edge(f"ext:{fid}", cn, f"row:{fid}", "extracted"), edge(f"inst:{fid}", f"row:{fid}", f"table:{t}", "row of")]
            for col, table in LINKS.items():
                if f.get(col):
                    n, e = entity(table, f[col])
                    ns += n
                    es += e + [edge(f"fk:{fid}:{col}", f"row:{fid}", f"row:{f[col]}", col)]
        all_ns |= set(ns)
        all_es |= set(es)
        counts = ", ".join(f"{sum(t == x for x, _ in here)} {x}" for x in FACT_TABLES if any(t == x for t, _ in here))
        step("B", f"Extract facts from {c['chunk_id']}",
             f"The LLM read {c['chunk_id']} ({c['heading']}) and returned {len(here)} row(s): {counts}. Highlighted text is each row's verbatim quote.",
             "Rows are what SQL can filter and join. source_chunk and quote let an answer cite this exact passage. "
             "topic_id, owner_id, raised_by, and meeting_id link each row to topic, person, and meeting rows.",
             ns, es,
             passage={**{k: c[k] for k in ("chunk_id", "doc_id", "section", "heading", "classification", "body")},
                      "title": doc["title"], "quotes": [f["quote"] for _, f in here]},
             tables=[{"caption": f"→ {t} row {f[FACT_TABLES[t]]}", "rows": [{"field": k, "value": v} for k, v in f.items() if k != "quote"]}
                     for t, f in here])

    meets = [m for m in facts["meetings"] if m["doc_id"] == did]
    ns, es = set(all_ns), set(all_es)
    for m in meets:
        n, e = entity("meetings", m["meeting_id"])
        ns |= set(n)
        es |= set(e)
        for a in facts["attendance"]:
            if a["meeting_id"] == m["meeting_id"]:
                n, e = entity("people", a["person_id"])
                ns |= {*n, "table:attendance"}
                es |= {*e, edge(f"att:{a['meeting_id']}:{a['person_id']}", f"row:{a['person_id']}", f"row:{m['meeting_id']}", "attended")}
    with_facts = len({f["source_chunk"] for _, f in mine})
    step("B", "Extraction summary",
         f"{did} produced " + (", ".join(f"{sum(t == x for x, _ in mine)} {x}" for x in FACT_TABLES) if mine else "no fact rows")
         + f" from {with_facts} of {len(cs)} chunks"
         + "".join(f", plus meeting {m['meeting_id']} with {sum(a['meeting_id'] == m['meeting_id'] for a in facts['attendance'])} attendance rows" for m in meets) + ".",
         "Chunks without facts add no rows but stay searchable as evidence. Meetings and attendance rows also come from facts.json (simulated extraction).",
         sorted(ns), sorted(es),
         matches=[{"table": x, "rows from this doc": sum(t == x for t, _ in mine)} for x in FACT_TABLES])

    cls, extra = doc["classification"], [f for _, f in mine if rank(f["classification"]) > rank(doc["classification"])]
    gets = [lvl for lvl in LEVELS if rank(cls) <= rank(lvl)]
    step("C", "Clearance split",
         f"{did} is classified {cls}, so its rows are copied into " + ", ".join(f"{g}.sqlite" for g in gets) + "."
         + (f" {len(extra)} of its facts are classified higher than the document and go to fewer files." if extra else ""),
         "ingest.py writes one SQLite file per clearance and copies a row only when its classification ≤ that level. "
         "A caller's queries open only their own file, so restricted rows are physically absent.",
         [dn, *(f"db:{g}" for g in gets)], [edge(f"copy:{g}", dn, f"db:{g}", "copied to") for g in gets],
         matches=[{"db file": f"{lvl}.sqlite", "receives": "yes" if lvl in gets else "no",
                   "chunks": sum(rank(c["classification"]) <= rank(lvl) for c in cs),
                   "facts": sum(rank(f["classification"]) <= rank(lvl) for _, f in mine)} for lvl in LEVELS])

    note = "Real Auto-Ontology catalogs SQL tables; it does not read documents. Extraction (stage B) is a separate LLM step. This catalog covers the schema, so it is the same for every document."
    step("D", "Compile terms and attributes",
         f"The tables are catalogued into {len(ONTO['terms'])} business terms with synonyms (each maps_to a table) and {len(ONTO['attributes'])} attributes (SQL predicates).",
         "These are what the question planner matches question words against. " + note,
         [f"term:{t['name']}" for t in ONTO["terms"]] + [f"attr:{a['name']}" for a in ONTO["attributes"]] + [f"table:{t}" for t in ONTO["tables"]],
         [f"map:{t['name']}" for t in ONTO["terms"]] + [f"amap:{a['name']}" for a in ONTO["attributes"]],
         tables=[{"caption": "terms", "rows": [{"term": t["name"], "maps_to": t["maps_to"], "synonyms": ", ".join(t["synonyms"][:5])} for t in ONTO["terms"]]},
                 {"caption": "attributes", "rows": [{"attribute": a["name"], "sql": a["sql"], "synonyms": ", ".join(a["synonyms"])} for a in ONTO["attributes"]]}])
    step("D", "Compile relationships",
         f"{len(ONTO['relationships'])} foreign-key relationships connect the tables into a join graph.",
         "The planner walks this graph (BFS) to turn a question into JOINs. " + note,
         [f"table:{t}" for t in ONTO["tables"]], [f"rel:{rel_id(r)}" for r in ONTO["relationships"]],
         tables=[{"caption": "relationships", "rows": [{"join": f"{r['from']} = {r['to']}", "edge label": rel_label(r)} for r in ONTO["relationships"]]}])
    return {"elements": list(els.values()), "steps": steps}


def build(root):
    docs, chunks, facts = load(root)
    data = {"schema": schema_elements(), "questions": QUESTIONS,
            "personas": {p: f"{n} ({lvl})" for p, (n, lvl) in PERSONAS.items()},
            "docs": {d["doc_id"]: f"{d['doc_id']} {d['title']} ({d['classification']})" for d in docs},
            "ingest": {d["doc_id"]: ingest_trace(d, chunks, facts) for d in docs},
            "traces": {p: [ask(root, p, q) for q in QUESTIONS] for p in PERSONAS}}
    out = root / "build" / "index.html"
    out.write_text(PAGE.replace("__DATA__", json.dumps(data).replace("</", "<\\/")))
    print(f"wrote {out}")


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Leadership docs: ingestion and structured-first retrieval</title>
<script src="https://unpkg.com/cytoscape@3/dist/cytoscape.min.js"></script>
<style>
body{margin:0;font:14px system-ui,sans-serif;display:grid;grid-template-columns:1fr 520px;grid-template-rows:auto 1fr auto;height:100vh;color:#1f2937}
header{grid-column:1/3;padding:8px 12px;border-bottom:1px solid #ddd;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
header h1{font-size:15px;margin:0 12px 0 0}
.mode label{padding:4px 8px;border:1px solid #9ca3af;border-radius:4px;cursor:pointer}
.mode label:has(input:checked){background:#1f2937;color:#fff}
.mode input{margin:0 4px 0 0}
#cy{min-height:0;position:relative}
#tip{position:absolute;z-index:9;background:#111827;color:#fff;padding:4px 8px;border-radius:4px;font-size:13px;max-width:420px;pointer-events:none;display:none}
aside{overflow:auto;padding:12px;border-left:1px solid #ddd}
aside h3{margin:0 0 6px}
aside .actor{display:inline-block;background:#eef2ff;color:#3730a3;padding:2px 6px;border-radius:4px;font-size:12px;margin:0 0 6px}
aside .what,aside .why{margin:6px 0}
aside .detail{color:#6b7280;font-size:12px}
aside pre{background:#f3f4f6;padding:8px;white-space:pre-wrap;font-size:12px}
aside table{border-collapse:collapse;font-size:12px;margin:4px 0 10px}aside td,aside th{border:1px solid #ddd;padding:2px 4px;text-align:left;vertical-align:top}
aside caption{text-align:left;font-weight:bold;padding:2px 0}
aside ol{padding-left:20px;font-family:ui-monospace,monospace;font-size:12px}
mark{background:#fde047;padding:0 2px}
.passage{border-left:4px solid #16a34a;padding:6px 10px;background:#f0fdf4;white-space:pre-wrap;font-size:13px;max-height:40vh;overflow:auto;position:relative}
.legend span{display:inline-block;width:12px;height:12px;margin:0 4px 0 10px;vertical-align:middle}
footer{grid-column:1/3;padding:6px 12px;border-top:1px solid #ddd;font-size:12px;color:#555}
[hidden]{display:none!important}
</style></head><body>
<header><h1>Auto-Ontology-style reasoning (emulated)</h1>
<span class="mode" role="radiogroup" aria-label="Mode"><label><input type="radio" name="mode" value="ingest">1. Ingestion</label>
<label><input type="radio" name="mode" value="qa" checked>2. Question answering</label></span>
<label id="docpick" hidden>Document <select id="doc"></select></label>
<span id="qapick"><label>Persona <select id="persona"></select></label>
<label>Question <select id="question"></select></label></span>
<button id="prev">Prev</button><button id="next">Next</button><button id="play">Play</button>
<span id="pos"></span><span class="legend" id="legend"></span></header>
<div id="cy" role="img" aria-label="Schema and instance graph for the selected trace"><div id="tip"></div></div>
<aside id="panel" aria-live="polite"></aside>
<footer id="foot"></footer>
<script>
const DATA = __DATA__;
const LAYERS = {intent:'#7c3aed tag', term:'#7c3aed round-rectangle', attr:'#a855f7 diamond', table:'#2563eb rectangle',
  entity:'#ea580c ellipse', fact:'#dc2626 ellipse', chunk:'#16a34a hexagon', doc:'#6b7280 barrel', db:'#0f766e round-pentagon'};
const X = {qa: {intent:0, term:0, attr:0, table:360, entity:900, fact:900, chunk:1260, doc:1580, db:1580},
  ingest: {doc:0, db:120, chunk:340, fact:680, entity:1020, table:1360, intent:1990, term:1990, attr:1990}};
const DBY = {qa: 220, ingest: 150};  // db nodes stack under the doc node
const FOOT = {qa: 'Columns, left to right: ontology (intents, terms, attributes), tables (schema graph), rows found, chunks, document (clearance DB files under it). Local demo: this page embeds every persona trace; a real deployment serves only the caller trace, computed against the caller clearance database.',
  ingest: 'Columns, left to right: document (clearance DB files under it), chunks, extracted fact rows, topic/person/meeting rows, tables, ontology. Real Auto-Ontology catalogs SQL tables; it does not read documents. Extraction is a separate LLM step, simulated here by extraction/facts.json.'};
document.getElementById('legend').innerHTML = Object.entries(LAYERS).map(([k,v]) => `<span style="background:${v.split(' ')[0]}"></span>${k}`).join('');
const cy = cytoscape({container: document.getElementById('cy'), elements: DATA.schema, layout: {name: 'preset'},
  style: [
    {selector: 'node', style: {label: 'data(label)', 'font-size': 15, 'text-valign': 'center', 'text-halign': 'right', 'text-margin-x': 6,
      'text-wrap': 'ellipsis', 'text-max-width': 210, width: 24, height: 24,
      'background-color': n => LAYERS[n.data('layer')].split(' ')[0], shape: n => LAYERS[n.data('layer')].split(' ')[1]}},
    {selector: 'edge', style: {width: 1.2, 'line-color': '#9ca3af', 'curve-style': 'bezier', 'target-arrow-shape': 'triangle',
      'target-arrow-color': '#9ca3af', 'arrow-scale': .8}},
    {selector: '.dim', style: {opacity: .2}},
    {selector: '.seen', style: {opacity: .45}},
    {selector: 'node.avail', style: {opacity: .8, 'border-width': 3, 'border-color': '#c084fc'}},
    {selector: 'node.lit', style: {opacity: 1, 'border-width': 4, 'border-color': '#facc15', 'z-index': 9, color: '#000',
      'text-background-color': '#fff', 'text-background-opacity': .85, 'text-background-padding': 2}},
    {selector: 'edge.lit', style: {opacity: 1, width: 4, 'line-color': '#f59e0b', 'target-arrow-color': '#f59e0b', label: 'data(label)',
      'font-size': 13, 'text-background-color': '#fff', 'text-background-opacity': .9, 'text-background-padding': 2, color: '#92400e'}}]});
const $ = id => document.getElementById(id);
Object.entries(DATA.personas).forEach(([k,v]) => $('persona').add(new Option(v, k)));
DATA.questions.forEach((q,i) => $('question').add(new Option(q, i)));
Object.entries(DATA.docs).forEach(([k,v]) => $('doc').add(new Option(v, k)));
const mode = () => document.querySelector('input[name=mode]:checked').value;
let trace, idx = 0, timer = null;

cy.on('mouseover tap', 'node', e => { const t = $('tip'), p = e.target.renderedPosition();
  t.textContent = e.target.data('label'); t.style.left = (p.x + 14) + 'px'; t.style.top = (p.y + 14) + 'px'; t.style.display = 'block'; });
cy.on('mouseout', 'node', () => $('tip').style.display = 'none');
cy.on('pan zoom', () => $('tip').style.display = 'none');

function place() {
  const rows = {}, xs = X[mode()];
  cy.nodes().forEach(n => {
    const layer = n.data('layer'), x = xs[layer], col = layer === 'db' ? 'db' : x, i = rows[col] = (rows[col] ?? -1) + 1;
    if (layer === 'table') n.position({x: x + (i % 2) * 260, y: Math.floor(i / 2) * 130 + (i % 2) * 65});
    else if (layer === 'db') n.position({x, y: DBY[mode()] + i * 52});
    else n.position({x: x + Math.floor(i / 24) * 300, y: (i % 24) * 52});  // wrap tall columns into sub-columns
  });
}
function load() {
  stop();
  const m = mode();
  $('docpick').hidden = m !== 'ingest'; $('qapick').hidden = m !== 'qa'; $('foot').textContent = FOOT[m];
  cy.elements('[id ^= "row:"], [id ^= "chunk:"], [id ^= "doc:"]').remove();
  trace = m === 'ingest' ? DATA.ingest[$('doc').value] : DATA.traces[$('persona').value][$('question').value];
  cy.add(trace.elements);
  place(); show(0);
}
function table(p, caption, rows) {
  if (!rows || !rows.length) return;
  const t = document.createElement('table'), keys = Object.keys(rows[0]);
  t.createCaption().textContent = caption;
  t.insertRow().append(...keys.map(k => Object.assign(document.createElement('th'), {textContent: k})));
  rows.forEach(r => { const tr = t.insertRow(); keys.forEach(k => tr.insertCell().textContent = r[k] ?? ''); });
  p.append(t);
}
function show(i) {
  idx = Math.max(0, Math.min(i, trace.steps.length - 1));
  const s = trace.steps[idx], get = id => cy.getElementById(id);
  cy.elements().removeClass('lit seen avail').addClass('dim');
  trace.steps.slice(0, idx).forEach(p => [...p.nodes, ...p.edges].forEach(id => get(id).addClass('seen')));
  (s.soft || []).forEach(id => get(id).removeClass('dim seen').addClass('avail'));
  [...s.nodes, ...s.edges].forEach(id => get(id).removeClass('dim seen').addClass('lit'));
  const focus = cy.$('.lit, .avail');
  cy.fit(focus.length ? focus.union(focus.connectedNodes()) : cy.elements(), 50);
  if (cy.zoom() > 1.3) cy.zoom({level: 1.3, renderedPosition: {x: cy.width() / 2, y: cy.height() / 2}});
  $('pos').textContent = `Step ${idx + 1} / ${trace.steps.length}`;
  const p = $('panel'); p.replaceChildren();
  const add = (tag, text, cls) => { const e = document.createElement(tag); e.textContent = text; if (cls) e.className = cls; p.append(e); return e; };
  add('h3', `${s.step}. ${s.title}`);
  if (s.actor) add('div', s.actor, 'actor');
  const para = (label, text, cls) => { const e = add('p', '', cls); e.append(Object.assign(document.createElement('b'), {textContent: label}), ' ' + text); };
  para('What happened.', s.what, 'what'); para('Why.', s.why, 'why');
  table(p, 'Matches', s.matches);
  if (s.hops && s.hops.length) { add('b', 'Join hops'); const ol = add('ol', ''); s.hops.forEach(h => ol.append(Object.assign(document.createElement('li'), {textContent: `${h.from} → ${h.to}: ${h.on}`}))); }
  if (s.detail) add('p', s.detail, 'detail');
  if (s.sql) add('pre', s.sql);
  table(p, 'Result rows', s.rows);
  if (s.passage) {
    const g = s.passage;
    add('h4', `${g.title} §${g.section} ${g.heading}`);
    add('p', `Chunk ${g.chunk_id}, classification ${g.classification}`);
    const box = add('div', '', 'passage');
    const spans = (g.quotes || [g.quote]).map(q => [g.body.indexOf(q), q]).filter(([at]) => at >= 0).sort((a, b) => a[0] - b[0]);
    let pos = 0;
    spans.forEach(([at, q]) => { if (at < pos) return; box.append(g.body.slice(pos, at), Object.assign(document.createElement('mark'), {textContent: q})); pos = at + q.length; });
    box.append(g.body.slice(pos));
    const first = box.querySelector('mark');
    if (first) box.scrollTop = first.offsetTop - 30;
  }
  (s.tables || []).forEach(t => table(p, t.caption, t.rows));
}
function stop() { clearInterval(timer); timer = null; $('play').textContent = 'Play'; }
document.querySelectorAll('input[name=mode]').forEach(r => r.onchange = load);
$('persona').onchange = $('question').onchange = $('doc').onchange = load;
$('prev').onclick = () => { stop(); show(idx - 1); };
$('next').onclick = () => { stop(); show(idx + 1); };
$('play').onclick = () => {
  if (timer) return stop();
  show(0); $('play').textContent = 'Pause';
  timer = setInterval(() => idx >= trace.steps.length - 1 ? stop() : show(idx + 1), 1800);
};
load();
</script></body></html>
"""

if __name__ == "__main__":
    build(root_arg().parse_args().root.resolve())
