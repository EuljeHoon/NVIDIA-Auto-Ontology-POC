---
doc_id: D5
title: Service.AI delivery check-in
doc_type: transcript
date: 2026-05-18
classification: director
meeting_id: M5
teams_channel: GDS / Service.AI
project: Service.AI
attendees: Luis Moreno; Ana Costa; Tomás Rivera
---

[00:00:04] Luis Moreno: Two weeks to launch, so let's be quick. Status first. All three engineers are hired, Priya started as tech lead in April, so my hiring action is done.
[00:00:15] Ana Costa: And the implementation plan went to Elena on April first. That's done too.
[00:00:20] Luis Moreno: Right, done. Now the changes, because the plan you two saw in February has moved. Launch is June first, not August first. That came back approved from above.
[00:00:32] Tomás Rivera: June first. Okay. That's tight for my desk.
[00:00:36] Luis Moreno: It is. So we cut to make the date. Ana, the build status?
[00:00:41] Ana Costa: The assistant and fault code lookup are ready. Engine diagnostics works on the two engine families we tested. Warranty information is stuck on the old warranty system, exactly as David warned. Parts lookup needs the dealer inventory feed, and that's not ready either.
[00:00:59] Luis Moreno: Then decided: warranty information and parts lookup move to phase two, after the pilot. We launch June first with the assistant, fault code lookup and engine diagnostics.
[00:01:11] Ana Costa: That's the right call. Both of those can come back in the fall.
[00:01:16] Luis Moreno: And voice input. Ana, you tested it in a shop.
[00:01:20] Ana Costa: We did. In a real shop with an air compressor running, it got about half the words wrong. It isn't ready.
[00:01:27] Luis Moreno: Then decided: voice input is dropped from the pilot. It's withdrawn, not postponed. Technicians type.
[00:01:35] Tomás Rivera: Fine by me. Wrong words would mean wrong answers.
[00:01:39] Luis Moreno: Now the good news. The pilot was twenty dealers. After the dealer council demo, fifty dealers asked to join, and we were told we can go beyond twenty if the budget allows.
[00:01:52] Ana Costa: Does it fit?
[00:01:54] Luis Moreno: It does. Funding is two million dollars. The cost estimate was one point five million, and with fifty dealers the new estimate is one point eight million dollars. So decided: the pilot goes from twenty dealers to fifty dealers.
[00:02:10] Tomás Rivera: Fifty dealers on day one?
[00:02:13] Luis Moreno: Fifty signed up. They come online over the first two weeks of June.
[00:02:18] Luis Moreno: To be clear on cost: the year-one cost estimate is now one point eight million dollars, replacing one point five. Still under the two million.
[00:02:28] Tomás Rivera: Then my desk is the problem. Fifty dealers means a lot more escalations. That's a medium risk for me.
[00:02:36] Luis Moreno: Logged. Risk, medium: support desk volume with fifty dealers. Mitigation?
[00:02:42] Tomás Rivera: An escalation button in the assistant that hands the case to my desk with the conversation attached, so we don't start from zero.
[00:02:51] Ana Costa: I have one too. The AWS Bedrock Guardrails will block some normal repair questions. Words like kill or inject mean something different in a shop. Medium.
[00:03:02] Luis Moreno: Logged. Risk, medium: guardrails block legitimate repair questions. Mitigation is the engineers review blocked answers every day at standup.
[00:03:12] Luis Moreno: Actions. Dealer onboarding was mine, due April thirtieth. With fifty dealers it moves to Tomás, and the new due date is May twenty-seventh.
[00:03:23] Tomás Rivera: I'll take dealer onboarding. May twenty-seventh.
[00:03:27] Luis Moreno: Ana, set up AWS Bedrock Guardrails for the launch by May twenty-seventh.
[00:03:32] Ana Costa: Guardrails by May twenty-seventh.
[00:03:35] Luis Moreno: Tomás, train your support desk for fifty dealers by May twenty-ninth.
[00:03:40] Tomás Rivera: May twenty-ninth.
[00:03:42] Luis Moreno: And I'll tell Elena about the scope cuts and the one point eight million by May twenty-second.
[00:03:49] Luis Moreno: Recap. Fifty dealers, replacing twenty. Live June first. Voice input dropped. Warranty information and parts lookup moved to phase two. Cost estimate one point eight million. Hiring and the plan are done.
[00:04:05] Ana Costa: Clear.
[00:04:07] Tomás Rivera: Clear. Let's launch.
[00:04:09] [Recording ends]
