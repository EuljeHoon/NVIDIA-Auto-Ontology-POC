---
doc_id: D1
title: GDS idea session: Service.AI
doc_type: transcript
date: 2026-02-10
classification: director
meeting_id: M1
teams_channel: GDS / Service.AI
project: Service.AI
attendees: Luis Moreno; Ana Costa; Tomás Rivera
---

[00:00:04] Luis Moreno: Okay, it's the three of us, let's go. Quick working session. Ana has an idea, and Tomás, I pulled you in because if it works it lands on your support desk. Ana, go.
[00:00:15] Ana Costa: So, one sentence. We build Service.AI, an AI-powered assistant that helps dealer technicians troubleshoot equipment and get to critical service information faster. It answers from our service manuals and shows the page it used.
[00:00:33] Tomás Rivera: That's most of my desk today. A tech is stuck on a machine, they call us, and we read them the manual over the phone.
[00:00:42] Luis Moreno: Okay. For the record, proposal one: build Service.AI, an AI assistant for dealer technicians that answers from the service manuals, with citations. Nothing is decided today, I'm just capturing ideas.
[00:00:58] Ana Costa: On how to build it, I'd propose we build it on AWS Bedrock in our own AWS account, not a vendor tool. The manuals are our data, and on AWS Bedrock we control the models and the guardrails.
[00:01:14] Luis Moreno: Fine with me. Proposal two: build on AWS Bedrock in our own account.
[00:01:20] Tomás Rivera: Can I add one? Techs are under a machine with greasy gloves. They can't type. I'd propose we support voice input, so a technician can just ask out loud.
[00:01:33] Ana Costa: That's doable. Speech to text in front of the same assistant.
[00:01:38] Luis Moreno: Proposal three: voice input. Now size. I don't want to hear the whole dealer network.
[00:01:45] Ana Costa: Something we can support by hand.
[00:01:49] Luis Moreno: Then I'd propose we start with a pilot of twenty dealers. Big enough to see real use, small enough that Tomás's team can hold their hands.
[00:01:59] Tomás Rivera: Twenty I can staff. More than that and I'd want to talk first.
[00:02:05] Luis Moreno: Proposal four: a pilot of twenty dealers. And timing. I'd propose we deliver the pilot by August first. That gives us the spring to build and the summer season to learn.
[00:02:18] Ana Costa: August first is realistic if we get funding in March.
[00:02:23] Luis Moreno: Proposal five: deliver the pilot by August first. Again, all proposals. I'll take them to Elena.
[00:02:31] Tomás Rivera: What would it actually cost?
[00:02:34] Ana Costa: I don't know yet. I can do a rough year-one cost estimate, the build team plus AWS Bedrock usage.
[00:02:43] Luis Moreno: Please. Ana, your rough year-one cost estimate is due February twentieth.
[00:02:49] Ana Costa: February twentieth, got it.
[00:02:52] Luis Moreno: And I'll pitch Service.AI to Elena in her review on February twenty-fourth. That one's mine.
[00:03:00] Tomás Rivera: Before we stop, risks. My worry is trust. Techs remember the old parts chatbot that made things up. If this gets one answer badly wrong, they won't come back.
[00:03:14] Luis Moreno: Log it. Risk, medium: technicians don't trust it after the old parts chatbot. Mitigation is the citations.
[00:03:23] Ana Costa: Mine is worse. If it gives a wrong torque or pressure value, someone gets hurt. That's a high risk.
[00:03:31] Luis Moreno: Agreed, high. What's the mitigation?
[00:03:34] Ana Costa: Numbers are only ever quoted from the manual, never generated. And AWS Bedrock Guardrails on top.
[00:03:42] Luis Moreno: Good. Risk, high: a wrong torque or pressure value, mitigated by quoting numbers from the manual only.
[00:03:52] Tomás Rivera: One more on voice. Shop floors are loud. Voice might be harder than it sounds.
[00:03:59] Ana Costa: True. We'd need to test it in a real shop.
[00:04:03] Luis Moreno: Noted, but let's keep it as a proposal for now. Let me recap. Proposals: build Service.AI on AWS Bedrock in our own account, with voice input, a pilot of twenty dealers, delivered by August first.
[00:04:19] Luis Moreno: Tasks: Ana's rough year-one cost estimate by February twentieth, and I pitch it to Elena on February twenty-fourth. Risks: trust after the parts chatbot, medium, and a wrong torque or pressure value, high.
[00:04:34] Ana Costa: That's it.
[00:04:36] Tomás Rivera: Works for me.
[00:04:38] Luis Moreno: Thanks both.
[00:04:40] [Recording ends]
