---
doc_id: D2
title: Service.AI business case (ATO Steering Committee pre-read)
doc_type: memo
date: 2026-03-09
classification: director
---

## [S01] Summary and decision requested

To: ATO Steering Committee. From: David Okafor, VP Aftermarket & Service; Priya Nair, CIO; Luis Moreno, Director, Global Data Science. Date: March 9, 2026.

This memo asks the Steering Committee to approve a 90-day pilot of Service.AI at its March 12 meeting. Service.AI is a proposed assistant for dealer service technicians. It answers diagnostic and repair questions from our service manuals and knowledge articles, with a citation to the source page for every answer, inside the Bobcat Direct dealer portal.

We are not asking for approval of a network-wide rollout. We are asking for funding and conditions for a pilot that tells us whether a rollout is worth it. The recommendation is to build Service.AI in-house with the Global Data Science team, in our existing AWS account, rather than buying a vendor product or outsourcing the build to an integration partner. Year-one cost for that option is estimated at $1.9M including the pilot build. The hard benefit case rests on warranty savings from fewer repeat repairs. The larger benefit, which the pilot should test rather than assume, is faster and more consistent diagnosis by a technician workforce that is getting less experienced every year.

## [S02] The problem

Dealer technicians spend too much of a repair looking for information. Across the roughly 40 dealers that share labor-operation timestamps with us, the average time from a machine arriving in the bay to a confirmed diagnosis is 3.4 hours for non-routine work, and close to 5 hours for hydraulic and electrical faults. Interviews with service managers suggest a large share of that time is spent searching manuals, searching knowledge articles, or waiting on a callback from a senior technician or from Technical Support.

The cost shows up in three places. First, repeat repairs: about 8.1% of warranty repairs return within 30 days for the same complaint. Second, warranty spend: we spent about $186M on warranty last fiscal year, of which roughly $14M is attributable to repeat repairs. Third, dealer capacity: the most recent dealer council survey found that about 70% of dealers have at least one technician opening they cannot fill, and average technician tenure at a dealer is under four years.

The information technicians need already exists. The problem is getting to the right page, for the right model and serial range, quickly. Today's Bobcat Direct search is keyword-based and returns knowledge articles of mixed age and quality alongside current manuals.

## [S03] Options analysis

We evaluated three options.

Option 1: Buy a vendor product. Two field-service AI vendors were evaluated in depth. Both demo well and would reach a demo quickly. Both require ingesting our service manuals into the vendor's environment, and their standard contracts grant broad rights to use customer content. Both price per technician per month, between $45 and $60, which at network scale (about 7,800 dealer technicians) is roughly $4.2M to $5.6M per year. Neither lets us enforce our own rules on how numeric specifications are handled. We do not recommend this option.

Option 2: Outsource the build to an integration partner. A partner builds the assistant on managed services in our cloud account and hands it over after the pilot. This buys experience, but the partner would spend its first months learning our manuals and rebuilding retrieval that our own team has already prototyped. The knowledge of why the system is tuned the way it is leaves when the contract ends, and every change after handover means buying the partner back. Evaluation would be designed by the same party that built the system. We do not recommend this option.

Option 3: Build in-house with Global Data Science. Our Global Data Science team builds Service.AI in the same AWS account that runs Bobcat Direct, using the cloud provider's managed agent services rather than hosting models ourselves. The team's ingest spike in February is already a working prototype on current service manuals, with spec tables extracted cleanly on about 95% of sampled pages, so this is the fastest path to a pilot. We own the service content pipeline, the guardrail rules and the evaluation. Dealer data and conversation logs stay in our account, the underlying model can be changed without rebuilding, there is no vendor lock-in, and cost per conversation is metered and capped by us. The assistant sits behind the existing Bobcat Direct sign-in. The main constraints are build capacity, since the team must add engineers for the build without pulling people off forecasting work, and operations, since on-call will be shared with IT cloud operations. This is the recommended option.

## [S04] Cost estimate

Estimates below are for Option 3.

- Pilot build by Global Data Science, including added engineering capacity: $0.85M.
- Content remediation for pilot models (manual structuring, article review): $0.40M. This work also improves Bobcat Direct search and would be needed regardless of Service.AI.
- Platform and model usage for the pilot: under $0.05M at an estimated $0.18 to $0.25 per conversation.
- Evaluation, safety review and pilot operations: $0.30M.
- Contingency and second-wave preparation: $0.30M.
- Total year one: approximately $1.9M.

At full network scale, usage cost depends heavily on conversation length and volume. A rough planning figure is $1.1M to $1.6M per year in usage at full adoption. A firmer cost model, including cost per resolved question, will be produced before any rollout decision. Pricing to dealers after the pilot is out of scope for this memo. Effects on Technical Support staffing are also out of scope for this memo.

## [S05] Expected benefits

- Time-to-diagnose: target a 20% reduction for pilot dealers, measured against comparable non-pilot dealers.
- Repeat repairs: at full rollout, a 15% reduction in the repeat-repair share of warranty cost, about $2.1M per year.
- Consistency: technicians get the same cited answer regardless of who they would otherwise have called.
- Workforce: published studies in other industries show the largest gains for the least experienced workers. If this holds for dealer technicians, it addresses the dealer staffing problem directly. The pilot should measure this by technician tenure.
- Content quality: the remediation work required for Service.AI improves the manuals and articles that every technician and Technical Support agent uses today.

The hard financial case at full rollout is close to break-even in year one. The recommendation rests on the strategic benefits, which the pilot is designed to test.

## [S06] Risk register

Risk 1: Incorrect safety-critical values. Severity: high. The assistant could state a wrong torque specification or hydraulic pressure value, for example by mixing values from two model years, and a technician could act on it. Mitigation: numeric specifications are never generated, only quoted from the manual with page and revision; a dedicated red-team evaluation set with a zero-tolerance launch gate.

Risk 2: Stale or conflicting knowledge articles. Severity: high. A sample review found that about one in five knowledge articles conflicts with the current manual, usually through a superseded part number or a changed procedure step. Mitigation: index only articles reviewed within a defined window, and prefer the manual when the two disagree.

Risk 3: Liability exposure and dealer terms. Severity: high. The current dealer agreement does not contemplate an AI assistant, and a cited answer that departs from the manual creates new exposure for the company. Mitigation: a short pilot addendum to the dealer agreement, a sign-in disclaimer, and a design that shows the manual rather than paraphrasing specifications.

Risk 4: Usage cost above plan at scale. Severity: medium. Cost per conversation could exceed the estimate if conversations are longer than modeled or if a faulty integration generates runaway usage. Mitigation: per-conversation metering, per-dealer and overall alerts, and a hard monthly cap with graceful degradation.

Risk 5: Low technician adoption. Severity: medium. Technicians who have been let down by earlier tools, such as the parts chatbot, may not try the assistant or may stop after one bad answer. Mitigation: place the assistant inside Bobcat Direct with no new login, recruit a champion technician at each pilot dealer, and track weekly active use.

Risk 6: Build capacity and operations. Severity: medium. The in-house build needs more engineering capacity than Global Data Science has today, and the team has not run a dealer-facing service before. Mitigation: add engineers who work inside our account under Global Data Science, use managed services rather than hosting models ourselves, and share on-call with IT cloud operations.

## [S07] Pilot proposal

- Scope: 10 to 15 dealers in two North American regions, English only, current-production compact track loaders, skid-steer loaders and mini excavators.
- Users: dealer service technicians with named Bobcat Direct accounts.
- Duration: 90 days, targeting an early summer start.
- Content: current structured service manuals for pilot models and all current knowledge articles for those models, subject to the review window in Risk 2.
- Escalation: one-tap handoff to Technical Support with the conversation attached.
- Measures: time-to-diagnose against comparison dealers, weekly active technicians, technician answer rating, safety audit results, and cost per conversation.
- Gate: a readiness review by the Steering Committee before any dealer goes live.

French language support, older serial ranges and attachments are proposed for a second phase, informed by what pilot technicians ask about most.
