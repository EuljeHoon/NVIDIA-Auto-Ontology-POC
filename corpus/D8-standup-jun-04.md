---
doc_id: D8
title: Service.AI engineering standup
doc_type: transcript
date: 2026-06-04
classification: engineer
meeting_id: M8
teams_channel: Service.AI Engineering
project: Service.AI
attendees: Priya Raman; Ben Carter; Sofia Mendes; Jordan Lee; Maya Brooks
---

[00:00:03] Priya Raman: Morning. Numbers.
[00:00:05] Maya Brooks: Yesterday, June third: 24 dealers active, 188 conversations, 11 escalations to the support desk.
[00:00:14] Ben Carter: And 21 guardrail interventions, the worst day so far.
[00:00:18] Priya Raman: Twenty-one. Break it down.
[00:00:21] Ben Carter: 13 were the medical advice denied topic, all injector questions again. 2 were the violence filter, so the change worked. 2 were serial numbers. And 4 were the prompt attack filter.
[00:00:35] Priya Raman: Prompt attack? Nobody is attacking us.
[00:00:38] Jordan Lee: I looked at one. A tech pasted the fault code screen from the machine, and one line on that screen says ignore previous code. The filter reads that as someone trying to override the instructions.
[00:00:51] Priya Raman: Funny, but it blocks a real question. Ben, can you dig into the prompt attack blocks and come back with options by June eighth?
[00:00:59] Ben Carter: By June eighth.
[00:01:01] Priya Raman: Sofia, the injector fix. Thirteen blocks yesterday says we need it now.
[00:01:06] Sofia Mendes: It's ready. The new medical advice definition is about people and medicine, and fuel injector questions are listed as not covered. I tested it on all eighteen injector questions from the last two days, including How can I perform an injector test? None are blocked now. Real medical questions still are.
[00:01:25] Priya Raman: Then decided: we deploy Sofia's rewritten medical advice topic today.
[00:01:31] Sofia Mendes: I'll deploy after standup. So the rewrite task is done.
[00:01:35] Priya Raman: Done. Ben, violence filter?
[00:01:38] Ben Carter: Deployed yesterday morning, that's done. Also the dealer service bulletins are loaded, so that's done too.
[00:01:45] Priya Raman: Nice. Jordan?
[00:01:47] Jordan Lee: The serial number pattern is live as of last night. Done. Yesterday's two serial blocks were before it went live.
[00:01:55] Priya Raman: Maya, dashboard?
[00:01:58] Maya Brooks: The guardrail log uses a different session id, so the join is harder than I thought. Can I have until Monday?
[00:02:05] Priya Raman: Yes. Maya's dashboard moves from June fifth to June eighth. Ask Jordan if you get stuck on the join.
[00:02:12] Jordan Lee: Happy to help.
[00:02:14] Ben Carter: Escalations at eleven. That's the bulletins, which were loaded only yesterday afternoon.
[00:02:20] Priya Raman: Let's see if it drops tomorrow. Anything else?
[00:02:23] Sofia Mendes: No.
[00:02:25] Priya Raman: Recap. June third: 24 dealers, 188 conversations, 21 guardrail interventions, 11 escalations. Decided: deploy the new medical advice topic today. Ben looks at prompt attack blocks by June eighth. Maya's dashboard moves to June eighth.
[00:02:43] Maya Brooks: Thanks.
[00:02:45] [Recording ends]
