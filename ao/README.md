# Auto-Ontology for this PoC (step 3)

`./ao/up.sh` starts NVIDIA Auto-Ontology in Finch. The source is the git submodule `ao/auto-ontology`, pinned to upstream commit c4495670 and not modified. After cloning this repo, run `git submodule update --init` (up.sh also does this).

- **Models:** a LiteLLM proxy in front of Bedrock, using the `gdsdev` profile. GPT-6.1 Terra does reasoning, GPT-5.6 Terra the fast steps, and Cohere embed v4 and rerank 3.5 do search. No NVIDIA endpoints are called.
- **Access:** it reads our facts database as `ao_catalog`, which sees director rows only and never quotes or transcripts.
- **Ports:** everything binds to 127.0.0.1.

Workarounds, each kept small:
- `pad_embeddings.py` pads embeddings from 1536 to the 2048 dimensions Auto-Ontology hardcodes. Zeros don't change cosine similarity.
- `Dockerfile.corp-ca` is the upstream Dockerfile plus the Zscaler root CA. Without it, image builds fail TLS.
- `./ao/up.sh --creds` refreshes the AWS SSO credentials, which last about 8 hours.

To compile: `finch exec ao-backend python -m auto_ontology.semantic --database-name leadership`.
The output is exported to `ontology/generated/leadership.auto_ontology.json`.
