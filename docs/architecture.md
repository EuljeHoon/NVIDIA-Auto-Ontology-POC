# Architecture (current)

```mermaid
flowchart LR
    subgraph IN["Meeting transcripts (synthetic)"]
        T["corpus/D1..D6.md<br/>whole transcript + invite metadata<br/>(level, attendees)"]
    end

    subgraph EXT["Step 1: extraction (poc/extract.py)"]
        S55["Claude Sonnet 5.5<br/>Bedrock, gdsdev"]
        G["Gate: verbatim quote,<br/>known people, ISO dates"]
        R["extraction/runs/&lt;run&gt;/<br/>facts, changes, links, segments<br/>+ provenance"]
        S55 --> G --> R
    end
    T -->|"whole transcript +<br/>open earlier facts at or below its level"| S55

    subgraph PG["Facts Postgres (Finch, leadership-pg)"]
        KB["kb.*: meetings, attendance, documents,<br/>chunks (full-text), decisions, action_items,<br/>risks, topics, fact_events, fact_links"]
        RLS{{"Row-level security:<br/>level OR attended the meeting"}}
        Q["review.cards<br/>(queue)"]
    end

    subgraph ING["Step 2: ingest + review"]
        I["poc/ingest.py<br/>(ingest_writer, insert-only)"]
        UI["poc/review_app.py<br/>plain-sentence cards<br/>Approve / Keep separate / Reject"]
    end
    R --> I
    I -->|"new facts"| KB
    I -->|"changes to earlier facts"| Q
    Q --> UI
    UI -->|"approved → fact_events / fact_links<br/>(never overwrite)"| KB

    subgraph AO["Step 3: Auto-Ontology (Finch, 127.0.0.1 only)"]
        AOS["Auto-Ontology c4495670<br/>backend, ingestion, UI :3000"]
        AOPG[("ao-postgres<br/>terms, joins, vectors")]
        LL["LiteLLM proxy"]
        AOS --- AOPG
        AOS --> LL
    end
    LL -->|"GPT-6.1 / 5.6 Terra,<br/>Cohere embed + rerank"| BR["Amazon Bedrock"]
    KB -->|"ao_catalog login:<br/>director rows, no quotes/transcripts"| AOS
    AOS -->|"export"| ONT["ontology/generated/<br/>leadership.auto_ontology.json"]

    subgraph ASK["Answering (today)"]
        DQ["poc/demo_questions.py --as P#<br/>fixed SQL, runs as the person's login"]
    end
    KB --> RLS --> DQ
    DQ --> ANS["Answer + status + verbatim quote<br/>+ later changes"]

    NEXT["Next: agent planner uses Auto-Ontology<br/>for term/join mapping, runs SQL as the user"]:::next
    ONT -.-> NEXT
    NEXT -.-> DQ
    classDef next stroke-dasharray: 5 5
```

## Who sees what

| Login | Sees |
|---|---|
| `u_p1` … `u_p10` (one per person) | Rows at or below their level, plus rows from meetings they attended (capped at that meeting's level) |
| `ingest_writer` | Writes facts, insert-only. Cannot delete or rewrite quotes. |
| reviewers (Karen, Elena, Luis) | Only the review cards they're cleared for |
| `ao_catalog` (Auto-Ontology) | Director rows, structural columns only |
