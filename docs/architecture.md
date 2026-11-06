# Architecture (current)

```mermaid
flowchart TB
    T["Meeting transcript<br/>whole text + invite metadata<br/>(level, attendees)"]

    subgraph S1["Step 1: extraction - poc/extract.py"]
        direction TB
        M["Claude Sonnet 5.5 on Bedrock<br/>reads the whole transcript<br/>+ open earlier facts at or below its level"]
        UP["Extra small calls per higher level<br/>(only changes and links to those facts)"]
        G{"Quote gate<br/>exact quote, known people,<br/>real dates, real fact ids"}
        RUN["extraction/runs/RUN/D#.json<br/>facts, changes, links, segments<br/>+ provenance"]
        M --> UP --> G
        G -- "pass" --> RUN
        G -- "fail: retry once, then drop" --> M
    end

    subgraph S2["Step 2: ingest + human review"]
        direction TB
        I["poc/ingest.py<br/>login ingest_writer, insert-only"]
        NEW["New facts<br/>written directly"]
        CARD["Review cards<br/>anything touching an earlier fact"]
        UI{"poc/review_app.py<br/>Approve / Keep separate / Reject<br/>as the reviewer's own login"}
        I --> NEW
        I --> CARD --> UI
    end

    subgraph DB["Facts Postgres - leadership-pg"]
        direction TB
        KB["meetings, attendance, documents, chunks<br/>decisions, action_items, risks, topics"]
        EV["fact_events + fact_links<br/>(changes added, never overwritten)"]
        RLS{{"Row-level security<br/>your level OR you attended"}}
    end

    subgraph S3["Step 3: Auto-Ontology - Finch, 127.0.0.1 only"]
        direction TB
        AO["Auto-Ontology c4495670<br/>catalog ingest + compile"]
        LL["LiteLLM proxy"]
        BR["Bedrock<br/>GPT-6.1 / 5.6 Terra, Cohere embed + rerank"]
        ONT["9 terms, 10 join edges<br/>ontology/generated/"]
        AO --> LL --> BR
        AO --> ONT
    end

    ASK["Answer as a person<br/>poc/demo_questions.py --as P#<br/>status + quote + later changes"]
    NEXT["Next: agent planner<br/>Auto-Ontology maps the question,<br/>SQL runs as the user"]

    T --> M
    RUN --> I
    NEW --> KB
    UI -- "approved" --> EV
    KB -- "ao_catalog: director rows,<br/>no quotes or transcripts" --> AO
    KB --> RLS
    EV --> RLS
    RLS --> ASK
    ONT -.-> NEXT
    NEXT -.-> ASK
```

## Who sees what

| Login | Sees |
|---|---|
| `u_p1` … `u_p10` (one per person) | Rows at or below their level, plus rows from meetings they attended (capped at that meeting's level) |
| `ingest_writer` | Writes facts, insert-only. Cannot delete or rewrite quotes. |
| reviewers (Karen, Elena, Luis) | Only the review cards they're cleared for |
| `ao_catalog` (Auto-Ontology) | Director rows, structural columns only |
