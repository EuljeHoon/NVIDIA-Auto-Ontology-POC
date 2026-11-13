---
doc_id: D5
title: Service.AI implementation check-in
doc_type: transcript
date: 2026-06-16
classification: director
meeting_id: M5
teams_channel: GDS / Service.AI
project: Service.AI
attendees: Luis Moreno; Ana Costa; Tomás Rivera
---

[00:00:05] Luis Moreno: Alright, we're recording. Thanks for making this, both of you. It's been three months since we kicked Service.AI off, so this is a real implementation check-in, not an idea session this time. I want to do a quick status round first, then walk through what's changed against the plan, because a few things have moved. Ana, Tomás, that work for you?
[00:00:28] Ana Costa: Works for me.
[00:00:30] Tomás Rivera: Yep, go for it.
[00:00:33] Luis Moreno: Okay. Status round. Back in February, I took Service.AI to Elena and pitched it, and the two numbers you both pulled for me went straight into the business case. Ana, your rough year-one cost estimate and Tomás, your monthly call-volume number. Both of those got used, so those three tasks from February are done. The pitch, the cost estimate, the call volume. All closed.
[00:01:03] Ana Costa: Good. I wasn't sure the cost number survived, honestly.
[00:01:08] Luis Moreno: It did. It's moved since, but it survived. Second thing: we agreed back when the plan was approved that I'd hire three engineers. All three are hired and onboarded as of last week, so that task is done, and the risk I raised then, that hiring delays would push the launch, that risk is closed. Hiring is no longer a concern.
[00:01:34] Tomás Rivera: That's quick for three hires. Nice.
[00:01:38] Luis Moreno: It was tight but we got there. And the last status item, the implementation plan I owed, that's delivered. The team's been building against it. So that's the clean part of the update. Now the part that's changed.
[00:01:55] Ana Costa: This is the part I've been waiting for.
[00:01:58] Luis Moreno: [laughs] I know. Okay, first change, and it's the big one. We agreed the pilot would be ten dealers. It's now twenty dealers. The reason is simple: our data science team looked at it and ten dealers can't show a twenty percent change reliably. The sample's too small, the noise swamps the signal. So the decision is, the pilot expands from ten to twenty dealers.
[00:02:27] Ana Costa: Twenty makes the statistics honest, at least. Ten was always going to be hand-wavy.
[00:02:33] Luis Moreno: Right. That's exactly the argument. So, decided: the Service.AI pilot goes from ten dealers to twenty dealers.
[00:02:43] Tomás Rivera: That changes my escalation sizing, but let me hold that thought.
[00:02:48] Luis Moreno: Hold it, we'll come to it. Second change. The launch date. We'd set the launch for June first. That's not happening. The launch moves from June first to July fifteenth.
[00:03:02] Ana Costa: Because of the extra dealers, or something else?
[00:03:06] Luis Moreno: Partly the extra dealers, partly guardrail work we want to get right before anyone's touching live machines. So, decided: the launch date moves from June first to July fifteenth. Six weeks later than planned.
[00:03:22] Tomás Rivera: I'd rather we launch late and safe than on time and wrong.
[00:03:27] Luis Moreno: Same. Third change, and Ana this one's yours really. The cost. The year-one estimate was one point two million. It's now one point four five million. Two reasons. One, twenty dealers instead of ten. Two, our usage cost came in at thirty cents a conversation instead of the eighteen cents we assumed.
[00:03:52] Ana Costa: Thirty cents? We budgeted eighteen. Where did thirty come from?
[00:03:57] Luis Moreno: Longer conversations than we modeled, and more retrieval calls per answer because we're pulling manual pages for every torque and pressure figure. So the decision is, the year-one cost estimate rises from one point two million to one point four five million.
[00:04:15] Ana Costa: Okay, that thirty-cents number is exactly the thing I want to flag later. Note it.
[00:04:21] Luis Moreno: Noted, and I agree it's a risk, we'll get to it. Fourth change. Voice input. Tomás, this was your idea from February, the hands-free thing so techs could ask without putting the tablet down.
[00:04:36] Tomás Rivera: It was. Let me guess.
[00:04:39] Luis Moreno: It's dropped from the pilot. Voice input is out, and nothing replaces it. The techs will type or tap for the pilot. We just can't get the accuracy good enough in a loud bay in time, and it's not worth slipping the date further.
[00:04:56] Tomás Rivera: Yeah. I figured. The shop-floor noise was always going to kill it. No argument. For the record, I'm fine dropping it.
[00:05:05] Luis Moreno: Appreciate that. So, decided: voice input is withdrawn from the pilot, with no replacement. We can revisit it after we see pilot results, but it's not in scope now.
[00:05:17] Ana Costa: Good. One less thing to harden.
[00:05:20] Luis Moreno: Exactly. Now the technical confirmation, which is the good news. We've confirmed we're building on AWS Bedrock with AgentCore. I went through the AgentCore manual with the team this week. The key thing, and this matters for safety: torque and pressure values are quoted directly from the service manual, never generated by the model. The manual's exactly clear on this. It says, and I'm quoting, "numeric specifications must be retrieved verbatim from the source document and returned with a citation, never synthesized." So we retrieve the number, we cite the page, we never let the model make one up.
[00:06:02] Ana Costa: That's the whole ballgame for safety. If it invents a torque spec, someone over-tightens a hydraulic fitting and we've got a real problem.
[00:06:11] Luis Moreno: That's why it's non-negotiable. So, decided: we build on Bedrock with AgentCore, and all torque and pressure values are quoted from the manual, never generated.
[00:06:23] Tomás Rivera: Can you enforce that, or is it a guideline?
[00:06:27] Ana Costa: We can enforce it. We put a check in the pipeline: if the answer contains a numeric spec, it has to carry a manual citation or it doesn't go out. That's buildable.
[00:06:39] Luis Moreno: Good, and that's going to be one of your tasks. Okay, Ana, you've been sitting on the cost point. Go.
[00:06:46] Ana Costa: Right. My concern is usage cost. We planned eighteen cents a conversation and we're seeing thirty. If conversations keep running long, or techs lean on it more than we expect once it's live, thirty could become forty. The whole year-one number is sensitive to that one figure. I'd put it as a medium risk: Bedrock usage cost per conversation comes in higher than planned, and it drags the budget with it.
[00:07:15] Luis Moreno: That's a fair risk and I want it on the record. Ana's raising it as a medium risk: Bedrock usage cost per conversation is higher than we planned.
[00:07:25] Ana Costa: Medium, yes. Not a showstopper, but it needs watching from day one.
[00:07:30] Tomás Rivera: Can we cap conversation length, or trim the retrieval calls?
[00:07:35] Ana Costa: Maybe both, but I don't want to optimize before we've seen real traffic. Let's measure first.
[00:07:42] Luis Moreno: Agreed. Measure first. Okay, let me pull the new actions together so we all leave with the same list. Three new tasks.
[00:07:51] Luis Moreno: First, Ana, you're setting up the Bedrock guardrails and the numeric-quote check, the one that blocks any answer with a spec that isn't cited. That's due July first.
[00:08:04] Ana Costa: July first, guardrails and the numeric-quote check. Got it.
[00:08:09] Luis Moreno: Second, Tomás, you're sizing the escalation desk for twenty dealers, since we doubled the count. Due July eighth.
[00:08:18] Tomás Rivera: Escalation desk sized for twenty dealers, July eighth. That's the thought I was holding earlier. Twenty dealers means roughly double the escalation volume, so I'll rework the staffing.
[00:08:30] Luis Moreno: Perfect. Third one's mine. I'm telling Elena about the cost increase, the jump from one point two to one point four five, because she needs to know before it shows up anywhere else. That's due June twentieth. This week, basically.
[00:08:46] Ana Costa: You want the thirty-cents breakdown from me for that conversation?
[00:08:50] Luis Moreno: Yes, send me the per-conversation math so I'm not hand-waving at her.
[00:08:55] Ana Costa: Will do.
[00:08:57] Luis Moreno: Okay, so to recap the three new actions: Ana, Bedrock guardrails and the numeric-quote check by July first. Tomás, size the escalation desk for twenty dealers by July eighth. Me, tell Elena about the cost increase by June twentieth.
[00:09:14] Tomás Rivera: Clear on mine.
[00:09:16] Ana Costa: Clear on mine too.
[00:09:18] Luis Moreno: And just to close the loop on the decisions, so there's no confusion: pilot is twenty dealers not ten, launch is July fifteenth not June first, year-one cost is one point four five million not one point two, voice input is dropped, and we're on Bedrock with AgentCore with numbers always quoted from the manual. Anything I've missed?
[00:09:43] Ana Costa: No, that's the full picture. The twenty-dealer and the cost changes are the ones I'd want Elena to hear from you directly.
[00:09:51] Luis Moreno: She will, by Friday. Tomás, anything on your side?
[00:09:56] Tomás Rivera: Just the escalation sizing, which I've got. And I'm genuinely fine on the voice thing, don't feel bad about it.
[00:10:03] Luis Moreno: [laughs] I don't, but thank you. Okay. Good check-in, both of you. We're in better shape than the moving parts make it sound. Let's reconvene after launch. Thanks, everyone.
[00:10:16] Ana Costa: Thanks, Luis.
[00:10:18] Tomás Rivera: Thanks.
[00:10:20] [Recording ends]
