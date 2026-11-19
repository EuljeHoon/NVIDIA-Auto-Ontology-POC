---
doc_id: D7
title: Service.AI engineering standup
doc_type: transcript
date: 2026-06-03
classification: engineer
meeting_id: M7
teams_channel: Service.AI Engineering
project: Service.AI
attendees: Priya Raman; Ben Carter; Sofia Mendes; Jordan Lee; Maya Brooks
---

[00:00:03] Priya Raman: Morning. Numbers, Maya.
[00:00:06] Maya Brooks: Yesterday, June second: 19 dealers active, 141 conversations, and 9 escalations to the support desk.
[00:00:15] Priya Raman: Up from twelve. Guardrails?
[00:00:18] Ben Carter: 14 guardrail interventions yesterday. 5 were the violence filter again, 4 were serial numbers in the sensitive information filter, and 5 were a denied topic.
[00:00:30] Priya Raman: A denied topic? We only have two.
[00:00:33] Sofia Mendes: It's the medical advice topic. A technician asked: How can I perform an injector test? And the guardrail blocked it as medical advice.
[00:00:42] Jordan Lee: Because of injector?
[00:00:44] Sofia Mendes: Yes. The topic definition says questions about injections or injecting, and the model reads fuel injector as close enough. All five denied-topic blocks were injector questions. Diesel techs ask that all day.
[00:00:57] Priya Raman: That's a bad one to block. A fuel injector test is a normal repair step.
[00:01:02] Sofia Mendes: I'd propose we rewrite the medical advice topic definition so it's about people and medicine, and add fuel injector questions as an example of what is not covered.
[00:01:13] Priya Raman: Agreed in principle. Write it today and test it on yesterday's five before we deploy. Sofia, rewrite the medical advice denied topic and test it by June fourth.
[00:01:23] Sofia Mendes: By June fourth.
[00:01:25] Priya Raman: Sofia, your labeling from yesterday?
[00:01:28] Sofia Mendes: Done. All nine blocked conversations from launch day are labeled. The six violence blocks were all shut-off questions, kill the engine, kill switch. Nothing violent.
[00:01:39] Priya Raman: Then Ben's proposal stands. Decided: we lower the violence content filter on inputs from high to medium. Outputs stay at high.
[00:01:49] Ben Carter: I'll change it this morning.
[00:01:51] Priya Raman: Ben, deploy the violence filter change by today, June third.
[00:01:56] Ben Carter: Today.
[00:01:58] Priya Raman: Jordan, serials?
[00:02:00] Jordan Lee: The pattern works in test. I need one more review. Still on track for June fourth.
[00:02:06] Priya Raman: Good. Maya, dashboard?
[00:02:09] Maya Brooks: I have dealers and conversations in a query. Guardrails are in a different log, I'm joining them now. Still June fifth.
[00:02:17] Ben Carter: Escalations are up to nine. Most are still hydraulics and the missing bulletins. Bulletins load tomorrow.
[00:02:25] Priya Raman: Good. Anything else?
[00:02:27] Jordan Lee: Some technicians paste the whole fault code screen. It's long but it works.
[00:02:33] Priya Raman: Keep an eye on it. Recap. June second: 19 dealers, 141 conversations, 14 guardrail interventions, 9 escalations. Decided: violence filter on inputs to medium, Ben today. Sofia rewrites the medical advice topic by June fourth. Jordan's serials June fourth, Maya's dashboard June fifth.
[00:02:54] Maya Brooks: Got it.
[00:02:56] Sofia Mendes: Thanks.
[00:02:58] [Recording ends]
