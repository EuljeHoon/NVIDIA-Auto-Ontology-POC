---
doc_id: D13
title: Service.AI engineering standup
doc_type: transcript
date: 2026-06-11
classification: engineer
meeting_id: M13
teams_channel: Service.AI Engineering
project: Service.AI
attendees: Priya Raman; Ben Carter; Sofia Mendes; Jordan Lee; Maya Brooks
---

[00:00:03] Priya Raman: Morning. Numbers.
[00:00:05] Maya Brooks: Yesterday, June tenth: 44 dealers active, 381 conversations, 7 escalations to the support desk. And 11 guardrail interventions, up from six.
[00:00:16] Priya Raman: Up. Why?
[00:00:18] Jordan Lee: 7 of the 11 were the denied topic for safety bypasses. Technicians asking how to bypass the seat bar interlock. Same two dealers as yesterday, plus one more. The other 4 were 2 violence filter on outputs and 2 serial numbers.
[00:00:33] Priya Raman: Those seven are correct blocks. I'm not loosening that. Decided: we keep blocking questions about bypassing safety interlocks.
[00:00:42] Jordan Lee: For the message, I'd show: this can't be bypassed for safety reasons, here's the safety bulletin and how to fix the interlock instead.
[00:00:51] Priya Raman: Good. Decided: safety blocks show a message that links the safety bulletin, instead of the generic block. Jordan, ship it by June twelfth, same task as yesterday.
[00:01:02] Jordan Lee: By June twelfth.
[00:01:04] Priya Raman: I'll also tell the support desk about those three dealers. Sofia, grounding?
[00:01:09] Sofia Mendes: Full results. Maya and I labeled four hundred answers from last week, so that test is done. At a threshold of 0.7, the grounding check would block 9 percent of good answers. Too many.
[00:01:22] Sofia Mendes: At 0.5, it blocks about 1 percent of good answers and still catches most of the answers the manual doesn't support.
[00:01:30] Ben Carter: One percent is something we can live with.
[00:01:33] Priya Raman: Agreed. Decided: we turn on the contextual grounding check at a threshold of 0.5, not 0.7.
[00:01:41] Sofia Mendes: I'll turn it on tomorrow morning.
[00:01:45] Priya Raman: Then Sofia turns on the grounding check by June twelfth.
[00:01:49] Maya Brooks: The escalation reason field is half done. Ben helped. On track for tomorrow.
[00:01:55] Ben Carter: I'd raise a risk with grounding on. Interventions will go up on day one, and if the number jumps people will think something broke.
[00:02:04] Priya Raman: Fair, low risk. Mitigation: Maya's dashboard shows the grounding blocks as their own line.
[00:02:11] Maya Brooks: I can do that.
[00:02:13] Priya Raman: Recap. June tenth: 44 dealers, 381 conversations, 11 guardrail interventions, 7 escalations. Decided: keep blocking safety bypasses, with a safety bulletin message. Decided: grounding check at 0.5, on by June twelfth. The grounding test is done.
[00:02:33] Sofia Mendes: Thanks.
[00:02:35] [Recording ends]
