---
doc_id: D14
title: Service.AI engineering standup
doc_type: transcript
date: 2026-06-12
classification: engineer
meeting_id: M14
teams_channel: Service.AI Engineering
project: Service.AI
attendees: Priya Raman; Ben Carter; Sofia Mendes; Jordan Lee; Maya Brooks
---

[00:00:03] Priya Raman: Morning, end of week two. Numbers.
[00:00:06] Maya Brooks: Yesterday, June eleventh: 46 dealers active, 409 conversations, 5 guardrail interventions, and 6 escalations to the support desk.
[00:00:16] Priya Raman: Five guardrail interventions, from twenty-one last week. Sofia, grounding?
[00:00:21] Sofia Mendes: Turned on at 0.5 this morning, so that's done. Yesterday's five are from before it was on. We'll see its numbers on Monday.
[00:00:30] Priya Raman: Good. Jordan?
[00:00:32] Jordan Lee: The safety message is live. A seat bar interlock question now gets the safety bulletin and the repair steps. Done.
[00:00:40] Maya Brooks: And the escalation reason field is live. The support desk picks a reason, and it shows on the dashboard. Done.
[00:00:47] Priya Raman: Great week. I want to close one risk. Last week I logged that blocked answers make technicians give up. Blocks are down to a handful and repeat users are up every day. That risk is closed.
[00:01:01] Sofia Mendes: Agreed.
[00:01:03] Ben Carter: One idea for next week. The same thirty manual questions come up all day, like the hydraulic filter interval. I'd propose we cache the answers to the most common manual questions, so we don't pay AWS Bedrock for the same answer a hundred times.
[00:01:20] Priya Raman: Interesting, but caching answers when the manual changes worries me. It's a proposal for now: cache common answers. We decide next week. Ben, bring numbers on how often the top questions repeat by June seventeenth.
[00:01:34] Ben Carter: By June seventeenth.
[00:01:36] Jordan Lee: If we cache, the cached answer still has to go through the guardrails.
[00:01:41] Ben Carter: Yes, it would.
[00:01:43] Priya Raman: Write that in your numbers. Maya, can you put together a weekly summary from the dashboard that I can send up to Luis, by Monday, June fifteenth?
[00:01:53] Maya Brooks: By June fifteenth. Dealers, conversations, guardrails and escalations per day?
[00:01:59] Priya Raman: Yes, plus what we changed this week.
[00:02:02] Sofia Mendes: On Ben's low risk about grounding: I'll watch Monday's number and post it in the channel.
[00:02:08] Priya Raman: Thanks. Recap. June eleventh: 46 dealers, 409 conversations, 5 guardrail interventions, 6 escalations. Grounding, safety message and escalation reason are done. The risk about technicians giving up is closed. Proposal: cache common answers, Ben's numbers by June seventeenth. Maya's weekly summary by June fifteenth.
[00:02:31] Jordan Lee: Have a good weekend.
[00:02:33] [Recording ends]
