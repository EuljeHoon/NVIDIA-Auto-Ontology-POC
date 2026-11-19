---
doc_id: D10
title: Service.AI engineering standup
doc_type: transcript
date: 2026-06-08
classification: engineer
meeting_id: M10
teams_channel: Service.AI Engineering
project: Service.AI
attendees: Priya Raman; Ben Carter; Sofia Mendes; Jordan Lee; Maya Brooks
---

[00:00:03] Priya Raman: Morning. Maya, start with the dealer count from Friday.
[00:00:07] Maya Brooks: Yes. The sixty-two was wrong. My join counted each dealer twice when a technician had two sessions. A correction for Thursday, June fourth: it was 31 dealers active, not 62.
[00:00:20] Priya Raman: Thirty-one makes a lot more sense. Thanks for finding it.
[00:00:24] Maya Brooks: The dashboard is fixed and live, with a test for the double count. So the dashboard task is done.
[00:00:31] Priya Raman: Great. Then numbers for Friday.
[00:00:34] Maya Brooks: Friday, June fifth: 33 dealers active, 270 conversations, 10 guardrail interventions, and 9 escalations to the support desk.
[00:00:44] Jordan Lee: Sorry about Friday's number. I should have checked it before I said it.
[00:00:48] Priya Raman: It's fine, that's what Monday is for. Ben, prompt attack options?
[00:00:53] Ben Carter: Done looking. Of the ten guardrail interventions on Friday, 3 were prompt attack, all pasted fault code screens. Two options. Lower the prompt attack filter, or wrap the pasted screen in input tags so the guardrail only checks what the tech typed.
[00:01:09] Priya Raman: I don't want to lower the prompt attack filter. Decided: we keep the prompt attack filter at high, and pasted fault code screens go inside input tags.
[00:01:19] Ben Carter: Agreed. I can build the input tags by June tenth.
[00:01:23] Priya Raman: You also have the escalation button for June tenth. Can you do both?
[00:01:27] Ben Carter: Tight, but yes.
[00:01:29] Priya Raman: Okay. Ben builds the input tags for pasted screens by June tenth.
[00:01:34] Sofia Mendes: Quick one. The other 7 interventions on Friday were mixed: some violence filter on outputs, a few serial numbers in an older format. Nothing alarming.
[00:01:44] Jordan Lee: The old serial format is mine. I'll extend the pattern to the older serials by June ninth.
[00:01:51] Priya Raman: Thanks, Jordan. Sofia, the grounding write-up is still for tomorrow?
[00:01:56] Sofia Mendes: Tomorrow, June ninth.
[00:01:58] Priya Raman: Good. Anything else?
[00:02:00] Maya Brooks: The dashboard updates every morning now, so I'll read the numbers from it each day.
[00:02:06] Priya Raman: Perfect. Recap. Correction: June fourth was 31 dealers. June fifth: 33 dealers, 270 conversations, 10 guardrail interventions, 9 escalations. Decided: prompt attack filter stays at high, pasted screens go in input tags, Ben by June tenth. Jordan's older serials by June ninth.
[00:02:26] Ben Carter: Got it.
[00:02:28] [Recording ends]
