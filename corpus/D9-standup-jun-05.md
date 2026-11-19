---
doc_id: D9
title: Service.AI engineering standup
doc_type: transcript
date: 2026-06-05
classification: engineer
meeting_id: M9
teams_channel: Service.AI Engineering
project: Service.AI
attendees: Priya Raman; Ben Carter; Sofia Mendes; Jordan Lee; Maya Brooks
---

[00:00:03] Priya Raman: Morning, last standup of the week. Numbers.
[00:00:06] Jordan Lee: I'll do them today, Maya's on the dashboard. I ran her draft query. Yesterday, June fourth: 62 dealers active.
[00:00:15] Priya Raman: Sixty-two? We only have fifty dealers.
[00:00:18] Jordan Lee: That's what the query says. I'll check it, but I'm reporting what it gave me.
[00:00:23] Maya Brooks: It might be my join. I'll look today.
[00:00:26] Jordan Lee: Conversations yesterday were 255, and escalations were 10.
[00:00:31] Ben Carter: Guardrails were 12 yesterday. That's down from 21, because the injector questions stopped being blocked.
[00:00:38] Sofia Mendes: Zero injector blocks since the deploy. The medical advice fix is working.
[00:00:43] Priya Raman: Good. Ben, escalations?
[00:00:46] Ben Carter: Ten. The support desk says the handoff is slow, they have to ask the tech to repeat everything.
[00:00:53] Priya Raman: That's the escalation button the support team asked for. Decided: we ship the escalation button next week, it sends the conversation with the case to the support desk.
[00:01:04] Priya Raman: Ben, ship the escalation button by June tenth.
[00:01:08] Ben Carter: June tenth.
[00:01:10] Maya Brooks: Can I propose something small? When the assistant cites a manual page, we could show a thumbnail of the page, so the tech sees the diagram.
[00:01:20] Priya Raman: I like it, but it's not urgent. It's a proposal for now: citation page thumbnails. We'll come back to it.
[00:01:28] Sofia Mendes: I'd add one for later too. I want to look at answers the guardrails didn't catch. Answers that cite the manual but say something the page doesn't say.
[00:01:39] Priya Raman: That's the contextual grounding check in AWS Bedrock Guardrails. Sofia, write up what turning it on would mean by June ninth.
[00:01:47] Sofia Mendes: By June ninth.
[00:01:49] Priya Raman: Maya, the number. Please fix the dealer count before Monday's standup.
[00:01:55] Maya Brooks: I will. Monday.
[00:01:57] Priya Raman: Recap. June fourth: 62 dealers, which is probably wrong, 255 conversations, 12 guardrail interventions, 10 escalations. Decided: the escalation button, Ben by June tenth. Proposal: citation thumbnails. Sofia's grounding write-up by June ninth.
[00:02:16] Jordan Lee: Have a good weekend.
[00:02:18] [Recording ends]
