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

[00:00:05] Luis Moreno: Okay, I think it's just the three of us, so let's just get going. This is an informal working session. Ana pinged me last week with an idea, I liked it enough to want twenty minutes on it, and I pulled Tomás in because if it's any good it lands on his floor eventually. Ana, it's your idea. Go.
[00:00:28] Ana Costa: Thanks. So, the idea, in one sentence. We build Service.AI, an assistant that answers dealer technicians' repair questions from the service manuals, with citations back to the source.
[00:00:44] Luis Moreno: Say the citations part again, because I think that's the whole thing.
[00:00:49] Ana Costa: Right. A technician asks it something like, this loader is throwing a hydraulic fault, what do I check. And instead of guessing, it answers from the actual service manual and it shows you the exact page and section it pulled from. So the tech can verify it.
[00:01:09] Tomás Rivera: So it's not making stuff up, it's pointing you at the manual faster.
[00:01:14] Ana Costa: Exactly. It's a faster way into the manual. It doesn't replace the manual.
[00:01:20] Luis Moreno: I like that framing. Okay, so for the record, the proposal on the table is: build Service.AI, an assistant that answers dealer technicians' repair questions from the service manuals, with citations. That's proposal one. Tomás, give me the reality. Your team is the one those techs call today.
[00:01:44] Tomás Rivera: Yeah. So today a tech at a dealership, if they're stuck, they dig through the manual, or they call a senior tech, or they call us, Technical Support. And honestly a lot of what we do is just reading the manual to them over the phone. So the shape of this makes sense to me. My worry is trust, but let me hold that.
[00:02:08] Luis Moreno: Hold it, we'll do risks at the end. Ana, how big do we start? Because I don't want to hear "the whole network."
[00:02:16] Ana Costa: No, definitely not. I'd want something small and controlled.
[00:02:21] Luis Moreno: Then let me put a number down so we're concrete. I'd propose we start with a pilot of ten dealers. Small enough to support hands-on, big enough to learn something.
[00:02:35] Tomás Rivera: Ten feels manageable from a support standpoint.
[00:02:39] Ana Costa: Ten works for me.
[00:02:41] Luis Moreno: Okay. So proposal two, just a proposal, start with a pilot of ten dealers. Nobody's approving anything, I'm just capturing it. Ana, how would we actually build it?
[00:02:55] Ana Costa: So this is the other thing I feel strongly about. There are vendor tools out there that do a version of this, and we could go buy one. I don't think we should. I'd propose we build it on AWS Bedrock in our own AWS account, instead of buying a vendor tool.
[00:03:16] Luis Moreno: Why build? Convince me, because buying is usually the easy yes.
[00:03:21] Ana Costa: Two reasons. One, the manuals are our content and our data, and I don't want to ship all of that to some third party. Two, if we build it on Bedrock in our own account, we control the models, we control the guardrails, and we're not locked in. We already have the AWS footprint.
[00:03:43] Tomás Rivera: And when it gives a bad answer, we can actually go fix it, instead of filing a ticket with a vendor.
[00:03:50] Ana Costa: Right.
[00:03:51] Luis Moreno: Okay, that's a good argument. So proposal three, build it on AWS Bedrock in our own AWS account instead of buying a vendor tool. Noted. Tomás, you had a feature thought earlier, you mentioned it in the hallway.
[00:04:08] Tomás Rivera: Yeah. So picture the tech. They've got greasy hands, they're half under a machine, they're not going to type. I'd propose we add voice input, so technicians can ask it hands-free.
[00:04:23] Ana Costa: Voice is nice. It's also more work.
[00:04:26] Tomás Rivera: Oh, for sure. I'm just saying if we want techs to actually use it, hands-free matters.
[00:04:33] Luis Moreno: Fair. So proposal four, voice input, so technicians can ask hands-free. I'll be honest, that one feels like a maybe-later to me, but I'll capture it as a proposal so we don't lose it.
[00:04:49] Ana Costa: That's fair.
[00:04:51] Luis Moreno: Alright. Risks. Ana, you go first, then Tomás, because I saw you biting your tongue.
[00:04:58] Ana Costa: My big one, and I'd call this a high risk, is a wrong number. If the assistant gives a wrong torque or pressure value, a tech could over-torque a fitting or set the wrong hydraulic pressure, and that's a safety and a warranty problem. That one scares me.
[00:05:19] Luis Moreno: Agreed, that's the one that keeps me up. So let's log it clearly: high risk, the assistant gives a wrong torque or pressure value. That has to be designed around from day one. Tomás, yours.
[00:05:35] Tomás Rivera: Mine is trust, and I'd put it at medium. We rolled out a parts lookup chatbot two years ago and it was bad, and the techs still bring it up. So the risk is the technicians don't trust it after the old parts chatbot. Even if this one is good, we're fighting that memory.
[00:05:57] Luis Moreno: Yeah. Logging that: medium risk, technicians don't trust it after the old parts chatbot. Good, that's real, and it's a rollout problem as much as a tech problem.
[00:06:10] Ana Costa: We could lean on the citations for that, actually. If it always shows its source, trust comes back faster.
[00:06:18] Luis Moreno: That's a nice link between the idea and the risk. Okay, I want to turn this into next steps, because the point of today is to get it in front of Elena, not to decide it ourselves. Here's what I'm thinking for actions. Ana, can you put together a rough year-one cost estimate?
[00:06:40] Ana Costa: Yes. Ballpark, build plus run. When do you need it?
[00:06:45] Luis Moreno: I need it before I see Elena. Let's say the rough year-one cost estimate from you, Ana, due February twentieth.
[00:06:54] Ana Costa: February twentieth, got it.
[00:06:57] Luis Moreno: Tomás, I want a real number on demand. Can you pull the monthly technician call volume, how many of these calls your team actually takes in a month?
[00:07:08] Tomás Rivera: I can pull that from the ticketing system. Same deadline?
[00:07:12] Luis Moreno: Same deadline. Pull monthly technician call volume, Tomás, due February twentieth. That gives me the demand side and the cost side in one place.
[00:07:24] Tomás Rivera: Done.
[00:07:25] Luis Moreno: And then the action on me is the big one. I'll take this to Elena. Pitch Service.AI to Elena, that's mine, due February twenty-fourth, which is when I've got time with her.
[00:07:40] Ana Costa: So you pitch, we give you the numbers to pitch with.
[00:07:44] Luis Moreno: Exactly. Let me recap the actions so they're on the record. Ana, rough year-one cost estimate, due February twentieth. Tomás, pull the monthly technician call volume, due February twentieth. Me, pitch Service.AI to Elena, due February twenty-fourth.
[00:08:05] Tomás Rivera: Clear.
[00:08:06] Ana Costa: Clear.
[00:08:08] Luis Moreno: And I want to say this plainly, because I don't want anyone walking away thinking we committed to something. Nothing is decided today. These are all proposals. I'm taking it to Elena, and she decides whether it goes any further.
[00:08:26] Ana Costa: Understood. Proposals, not decisions.
[00:08:29] Tomás Rivera: Yep.
[00:08:31] Luis Moreno: Let me just read back what we proposed, for the notes. One, build Service.AI, the assistant that answers technicians' repair questions from the manuals with citations. Two, start with a pilot of ten dealers. Three, build it on AWS Bedrock in our own account instead of buying a vendor tool. Four, add voice input so technicians can ask hands-free. And two risks logged, the wrong torque or pressure value, high, and technicians not trusting it after the old parts chatbot, medium.
[00:09:09] Ana Costa: That's everything.
[00:09:11] Tomás Rivera: One thing, do you want me to loop in anyone from my side before the twentieth?
[00:09:16] Luis Moreno: No, keep it tight for now. Just the call volume. If Elena bites, we widen the circle.
[00:09:24] Tomás Rivera: Works for me.
[00:09:26] Ana Costa: And if she wants a demo, I can throw together a quick prototype against one manual. Not promising it, just saying it's possible.
[00:09:35] Luis Moreno: Let's not promise a demo yet. One step at a time. Get me the numbers, I'll make the pitch, and we'll see what Elena says. Good session, both of you. This is a genuinely good idea, I just want it to survive contact with a budget conversation.
[00:09:54] Ana Costa: Thanks, Luis.
[00:09:56] Tomás Rivera: Thanks.
[00:09:58] Luis Moreno: Alright. Numbers by the twentieth, I'll see Elena on the twenty-fourth. We'll reconvene after that. Thanks, everyone.
[00:10:08] [Recording ends]
