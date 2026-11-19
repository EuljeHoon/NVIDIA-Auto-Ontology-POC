---
doc_id: D6
title: Service.AI engineering standup
doc_type: transcript
date: 2026-06-02
classification: engineer
meeting_id: M6
teams_channel: Service.AI Engineering
project: Service.AI
attendees: Priya Raman; Ben Carter; Sofia Mendes; Jordan Lee; Maya Brooks
---

[00:00:03] Priya Raman: Morning. First standup after launch, so numbers first, then blockers. Maya, you have yesterday's numbers?
[00:00:10] Maya Brooks: Yes. Yesterday, June first, launch day: 12 dealers active out of the fifty that signed up. The rest are still onboarding this week.
[00:00:20] Maya Brooks: Technicians had 84 conversations. 6 conversations were escalated to the support desk.
[00:00:27] Priya Raman: Twelve on day one is fine. Guardrails?
[00:00:31] Ben Carter: The guardrails stepped in 9 times yesterday. 6 of those were the violence content filter. Technicians typed things like how do I kill the engine, and kill means shut off.
[00:00:44] Jordan Lee: And the other 3 were the sensitive information filter. It masked machine serial numbers because they look like phone numbers. So a tech asks about serial B3NJ11234 and the answer comes back with the serial blanked out.
[00:00:58] Priya Raman: So 9 total: 6 violence filter, 3 sensitive information. None of them were real problems.
[00:01:05] Sofia Mendes: Not from what I've seen so far, but I've only looked at two.
[00:01:09] Ben Carter: I'd propose we lower the violence content filter on inputs from high to medium. Kill the engine shouldn't be blocked.
[00:01:17] Priya Raman: Let's not change a safety setting on two examples. Ben's proposal is open: lower the violence filter on inputs to medium. We decide once Sofia has looked at all of them.
[00:01:28] Priya Raman: Sofia, can you pull every blocked conversation from yesterday and label why it was blocked, by tomorrow, June third?
[00:01:35] Sofia Mendes: Yes, all nine, labeled by June third.
[00:01:38] Priya Raman: Jordan, the serial numbers.
[00:01:41] Jordan Lee: I can add a regex for our serial format to the guardrail, so serials are allowed and real phone numbers are still masked. By June fourth.
[00:01:50] Priya Raman: Do it. Jordan adds the serial number pattern to the sensitive information filter by June fourth.
[00:01:57] Maya Brooks: Can I raise one thing? I'm pulling these numbers by hand from three logs. It took me an hour.
[00:02:04] Priya Raman: Then that's your task. Maya, build a daily metrics dashboard query, dealers, conversations, guardrails and escalations per day, by June fifth.
[00:02:13] Maya Brooks: By June fifth. I'll start with the session logs.
[00:02:17] Ben Carter: Escalations look normal. Mostly hydraulic questions where the manual sends you to a dealer bulletin we haven't loaded.
[00:02:25] Priya Raman: Ben, load the dealer service bulletins into the knowledge base by June fifth.
[00:02:31] Ben Carter: June fifth, okay.
[00:02:33] Priya Raman: One risk I want written down. If techs hit a block on day one, they stop asking. Blocked answers make technicians give up on the assistant. Medium.
[00:02:45] Sofia Mendes: Mitigation is what we're doing, review every block daily.
[00:02:49] Priya Raman: Right, mitigation is the daily review of blocked answers. Anything else?
[00:02:54] Jordan Lee: Nope.
[00:02:56] Sofia Mendes: Nothing.
[00:02:58] Priya Raman: Recap. June first: 12 dealers, 84 conversations, 9 guardrail interventions, 6 escalations. Open proposal from Ben to lower the violence filter. Tasks: Sofia labels the blocks by June third, Jordan's serial pattern by June fourth, Maya's dashboard and Ben's bulletins by June fifth.
[00:03:18] Maya Brooks: Got it.
[00:03:20] Ben Carter: Thanks.
[00:03:22] [Recording ends]
