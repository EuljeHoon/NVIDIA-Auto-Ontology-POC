---
doc_id: D11
title: Service.AI engineering standup
doc_type: transcript
date: 2026-06-09
classification: engineer
meeting_id: M11
teams_channel: Service.AI Engineering
project: Service.AI
attendees: Priya Raman; Ben Carter; Sofia Mendes; Jordan Lee; Maya Brooks
---

[00:00:03] Priya Raman: Morning. Numbers.
[00:00:05] Maya Brooks: Yesterday, June eighth: 38 dealers active, 312 conversations, 8 guardrail interventions, 8 escalations to the support desk.
[00:00:15] Priya Raman: Guardrails keep going down. Good. Jordan?
[00:00:19] Jordan Lee: The older serial format is in the pattern and live. That's done.
[00:00:24] Priya Raman: Ben, escalation button and input tags?
[00:00:27] Ben Carter: The escalation button is the bigger one, and the support desk wants it badly. I'd rather not rush the input tags.
[00:00:34] Priya Raman: Then let's move it. Jordan, can you take the input tags for pasted fault code screens? Same date, June tenth.
[00:00:42] Jordan Lee: Sure, I'll take the input tags.
[00:00:44] Priya Raman: So the input tags task goes from Ben to Jordan, still due June tenth. Ben stays on the escalation button.
[00:00:51] Ben Carter: Thanks. I'll walk Jordan through what I have.
[00:00:55] Priya Raman: Sofia, the grounding write-up.
[00:00:58] Sofia Mendes: Done, it's in the channel. Short version. The contextual grounding check in AWS Bedrock Guardrails scores each answer against the manual pages it cited. Below a threshold, the answer is blocked.
[00:01:12] Sofia Mendes: I'd propose we turn on the contextual grounding check with a threshold of 0.7.
[00:01:18] Ben Carter: Point seven sounds strict. Won't it block good answers?
[00:01:22] Sofia Mendes: It might. That's why I want to test it on real traffic first.
[00:01:26] Priya Raman: Then it stays a proposal: grounding check at 0.7. We decide Thursday, after a test. Sofia, run the grounding check offline on last week's conversations and report how many good answers it would block, by June eleventh.
[00:01:40] Sofia Mendes: By June eleventh.
[00:01:42] Maya Brooks: Can I help label the good answers? I've read a lot of them for the dashboard.
[00:01:47] Sofia Mendes: Yes, please.
[00:01:49] Priya Raman: Maya, help Sofia label answers for the grounding test, also by June eleventh.
[00:01:55] Maya Brooks: Okay.
[00:01:57] Ben Carter: Escalations are at eight. The desk says most are now real dealer problems, not missing bulletins.
[00:02:04] Priya Raman: That's the right kind of escalation. Recap. June eighth: 38 dealers, 312 conversations, 8 guardrail interventions, 8 escalations. Jordan's serials are done. Input tags move from Ben to Jordan, due June tenth. Open proposal: grounding check at 0.7. Sofia and Maya test it by June eleventh.
[00:02:25] Jordan Lee: Got it.
[00:02:27] [Recording ends]
