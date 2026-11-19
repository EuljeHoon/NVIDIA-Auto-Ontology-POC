---
doc_id: D15
title: Service.AI engineering standup
doc_type: transcript
date: 2026-06-15
classification: engineer
meeting_id: M15
teams_channel: Service.AI Engineering
project: Service.AI
attendees: Priya Raman; Ben Carter; Sofia Mendes; Jordan Lee; Maya Brooks
---

[00:00:03] Priya Raman: Morning. Numbers for Friday.
[00:00:05] Maya Brooks: Friday, June twelfth: 47 dealers active, 428 conversations, 6 escalations to the support desk, and 4 guardrail interventions.
[00:00:15] Sofia Mendes: Of those 4, 1 was the grounding check, the first one. It caught an answer that gave a filter interval the manual page didn't say. That's exactly what it's for.
[00:00:26] Priya Raman: Good catch. And the other three?
[00:00:29] Jordan Lee: 2 were safety bypass questions with the new message, and 1 was the violence filter on an output.
[00:00:36] Priya Raman: Fine. Maya, the weekly summary?
[00:00:39] Maya Brooks: Done, it's in the channel. Two weeks, day by day, plus what we changed.
[00:00:45] Priya Raman: Thanks, I'll send it to Luis today. Now, open items, because I want a clean list. First, Ben's caching proposal is still open. We decide Wednesday with his numbers.
[00:00:57] Ben Carter: On track for June seventeenth.
[00:01:00] Priya Raman: Second, three dealers still haven't logged in. That's onboarding, not us, but Jordan, can you pull which ones and send the list to the support desk by June sixteenth?
[00:01:11] Jordan Lee: By June sixteenth.
[00:01:13] Sofia Mendes: Third, the grounding check. I'd propose we keep it at 0.5 for two more weeks and then look at 0.6.
[00:01:21] Priya Raman: That's a proposal: review the grounding threshold at the end of June. Sofia, put it on the agenda for June twenty-sixth.
[00:01:29] Sofia Mendes: June twenty-sixth.
[00:01:31] Maya Brooks: Can I ask what happens to my thumbnails after the pilot?
[00:01:35] Priya Raman: Still deferred until after the pilot. It's on the list.
[00:01:39] Ben Carter: One risk for the log. Some dealers are using it on weekends now, and nobody watches the dashboard on weekends.
[00:01:46] Priya Raman: Low. Mitigation: an alert if guardrail interventions jump on any day. Ben, set up the alert by June nineteenth.
[00:01:54] Ben Carter: June nineteenth.
[00:01:56] Priya Raman: Recap. June twelfth: 47 dealers, 428 conversations, 4 guardrail interventions, 6 escalations. Weekly summary done. Open: Ben's caching proposal, Sofia's grounding review, thumbnails deferred. Jordan's dealer list by June sixteenth, Ben's alert by June nineteenth.
[00:02:16] Jordan Lee: Got it.
[00:02:18] [Recording ends]
