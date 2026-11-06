---
doc_id: D1
title: ATO Steering Committee — Service.AI go/no-go (transcript)
doc_type: transcript
date: 2026-03-12
classification: director
meeting_id: M1
---

## [S01] Opening and agenda

[00:00:04] Elena Park: Okay, I think we have everyone. Tomás, are you on? I can see your name but no video.
[00:00:12] Tomás Rivera: I'm here. Camera's off, I'm on the contact center floor today and it's loud. I'll stay on mute unless I need to jump in.
[00:00:23] Elena Park: That's fine. Grace, you're in the room with us, good. Luis, I see you. Okay. So welcome, everybody. This is the ATO Steering Committee, and today is the one we've been working toward for about six weeks, which is the go/no-go on Service.AI. I want to be really clear up front about what we are deciding. We are not deciding whether to roll this out to the whole dealer network. We're deciding whether to fund and launch a pilot, and under what conditions. If we walk out of here with a yes and no conditions, I'll consider that a failure on my part.
[00:01:05] Marcus Webb: Noted. I'll hold you to that.
[00:01:09] Elena Park: Please do. Everyone should have the pre-read, the business case memo that went out Monday. I'm going to assume you've read it, and if you haven't, the summary on page one is honest, it's not a sales pitch. The agenda is roughly: business case and ROI, then build versus buy, which I know some of you have opinions on, then data readiness, then safety and guardrails, which I want to give real time to, then legal, sign-in and cost, pilot scope and metrics, and then we make the call and assign owners. We have an hour. I'll be strict about the parking lot.
[00:01:51] Priya Nair: Can I add one thing to the agenda? Just five minutes on cost per conversation. I know it's in the memo but the number moved since Monday.
[00:02:03] Elena Park: It's already on there, under sign-in and cost. But yes, flag the change when we get there.
[00:02:11] Priya Nair: Okay. Good.
[00:02:13] Hannah Brandt: And just so people know, I've got the dealer council chair's notes from last week. I'm not going to read them out, but if anything comes up about how dealers will react, I've got some color.
[00:02:28] Elena Park: Perfect. That's exactly what I want. Let me do thirty seconds of framing for anyone who's been heads down on other things. Service.AI is an assistant for dealer service technicians. A tech at a dealership is standing next to a machine, it's throwing a code, or the hydraulics are slow, or it won't regen, and today they either dig through the service manual on Bobcat Direct, search the knowledge articles, call a more senior tech, or call Tomás's team. Service.AI answers their diagnostic and repair questions from the manuals and the knowledge articles, with citations back to the source. It does not replace the manual. It is a faster way into the manual. That's the whole idea.
[00:03:16] David Okafor: And I'd add, it's for the dealer tech first. Not for our own field service engineers, not for customers, not for owner-operators. That came up in my staff meeting and I want to make sure we're aligned.
[00:03:32] Elena Park: Agreed, dealer technicians only for now. Okay. One more housekeeping thing. This meeting is being recorded and transcribed for the ATO record. The transcript goes to everyone on the steering committee distribution. So, you know, keep that in mind.
[00:03:49] Marcus Webb: Which is a polite way of saying don't say anything stupid.
[00:03:55] Elena Park: [laughs] It's a polite way of saying some things belong in other rooms. Alright. David, you're up first with the business case.

## [S02] Business case and ROI

[00:04:05] David Okafor: Thanks. So I'm not going to re-read the memo. I'll hit the three numbers that matter and then I want Marcus to poke at them, because he will anyway.
[00:04:17] Marcus Webb: I will.
[00:04:19] David Okafor: Number one is time-to-diagnose. Across the dealer network, from the warranty claim data and the dealer management system samples we got from about forty dealers, the average time from a machine arriving in the bay to a confirmed diagnosis is about three point four hours for anything that isn't routine maintenance. For hydraulic and electrical faults it's worse, closer to five. And a lot of that time is not the tech wrenching. It's the tech looking for the right procedure, or waiting on a callback.
[00:04:54] Luis Moreno: Just a caveat on that number. That's from the forty dealers who share labor-op timestamps with us, and they skew toward the bigger dealers. The smaller rooftops, my guess is it's longer, not shorter.
[00:05:09] David Okafor: Right, so if anything we're conservative. Number two is repeat repairs. That's a machine that comes back within thirty days for the same complaint. It's running about eight point one percent of warranty repairs. Every one of those is a second labor claim, sometimes a second set of parts, and an unhappy owner who tells his neighbor. Number three is warranty cost overall. We spent about a hundred and eighty-six million on warranty last fiscal year. The repeat-repair slice of that is roughly fourteen million.
[00:05:44] Marcus Webb: And the memo claims we take fifteen percent out of the repeat-repair slice.
[00:05:51] David Okafor: Fifteen percent out of the repeat-repair slice at full rollout. So call it two million a year, give or take. Plus the technician productivity piece, which shows up for the dealer, not for us directly, but it shows up for us in dealer satisfaction and in how fast machines get back to customers.
[00:06:13] Marcus Webb: Okay, so here's my problem with that. Two million a year is real money, but it's not transformational money. And the memo's year-one cost on the in-house option is what, one point nine?
[00:06:27] Priya Nair: One point nine for year one including the build. Run cost after that is lower, but it scales with usage.
[00:06:37] Marcus Webb: So the hard ROI, the stuff I can actually put in a forecast, is roughly break-even in year one at full rollout, and we're not at full rollout in year one. We're at a pilot.
[00:06:52] Elena Park: That's fair, and I don't want us to oversell it. I'd say the hard ROI is the floor, not the ceiling.
[00:07:01] Marcus Webb: Everyone says that about the floor.
[00:07:05] Elena Park: [laughs] They do. But let me finish. The floor is warranty. The thing I think is actually bigger is the dealer technician shortage. Hannah, you want to say the number?
[00:07:18] Hannah Brandt: The dealer council survey says about seventy percent of dealers have at least one open technician position they can't fill, and the average tenure of a tech at a dealer is under four years. So the people in the bays are increasingly new. A new tech with a good assistant is closer to a five-year tech. That's the pitch the dealers actually care about.
[00:07:45] Marcus Webb: Do we have any evidence that's true? That a new tech with a, with an assistant performs like an experienced one?
[00:07:54] Luis Moreno: Not ours. There's published work from other industries, automotive mostly, and some call-center studies, where the biggest gains go to the least experienced workers. I'd treat it as a hypothesis we test in the pilot, not a number we bank.
[00:08:11] Marcus Webb: Good. Then I want it in the pilot metrics as something we measure, not something we assume.
[00:08:19] Elena Park: Write that down. Luis, can you make sure tenure is a cut in the pilot analysis?
[00:08:27] Luis Moreno: Yes. We'll get it from the dealer's technician roster in Bobcat Direct, there's a hire date field, it's not always filled in but it's there for most.
[00:08:39] David Okafor: The other benefit, and it's in section five of the memo, is consistency. Right now the answer a tech gets depends on who picks up the phone. If it's one of Tomás's senior people, great. If it's someone in their second month, maybe they find the right article, maybe they don't.
[00:09:01] Tomás Rivera: I'll take that, it's true. Although I'd say my second-month people are reading from the same knowledge articles the tool would be reading from, so if the article is wrong, the tool's wrong too.
[00:09:15] David Okafor: Fair, and we'll get to content.
[00:09:19] Marcus Webb: Let me ask the question I'm going to get from the CEO. Why now? Why not wait a year and let the vendors mature and the prices drop?
[00:09:31] Priya Nair: Honestly, the prices will drop. I'd bet on that. But the expensive part of this isn't the model. It's getting our manuals and articles into a shape where any system can use them. That work doesn't get cheaper by waiting, and we have to do it anyway for the dealer portal search, which everyone already complains about.
[00:09:55] Hannah Brandt: Everyone does complain about it.
[00:09:58] Priya Nair: So the way I'd put it to the CEO is, a big chunk of year one is content work we'd do anyway, and the pilot tells us whether the assistant part is worth scaling.
[00:10:13] Marcus Webb: Okay. I can live with that framing. I want to see the content work broken out separately in the cost, though, so it doesn't all get charged to the AI line.
[00:10:27] Priya Nair: That's easy, it's already separate in my model, it just got rolled up in the memo.
[00:10:34] Elena Park: Good. Marcus, are you comfortable enough on the business case to move to build versus buy? Not convinced, comfortable enough.
[00:10:44] Marcus Webb: Comfortable enough to keep talking. I want a baseline. If we pilot, I want the warranty and repeat-repair numbers for those pilot dealers baselined before launch, by my team, not by the project team. No offense.
[00:10:59] David Okafor: None taken. That's actually better for us.
[00:11:03] Elena Park: Okay, that's an action for Marcus, we'll capture it at the end. Priya, build versus buy.

## [S03] Build in-house vs buy vs outsource

[00:11:11] Priya Nair: Okay. So the memo lays out three options and I'll go fast. Option one is buy a vendor product. There are three or four companies selling what they call AI for field service as a hosted product, and we talked to two of them seriously. Option two is outsource the build. An integration partner builds it for us in our cloud account, hands it over, and we run it afterwards. Option three is build it in-house, with Luis's Global Data Science team, in the AWS account we already run the dealer portal in, and we own the content pipeline, the guardrails and the evaluation.
[00:11:44] Marcus Webb: And the memo recommends three.
[00:11:46] Priya Nair: The memo recommends three. I'll be honest, I started this exercise leaning toward option two, and Luis talked me out of it. So I'll let him make the case, and then I'll tell you what still worries me.
[00:11:58] Luis Moreno: Thanks. I'll start with the thing I think decides it. The hard part of Service.AI is not the model. Everybody can rent the same models. The hard part is our content. Knowing which manual revision applies to which serial range, how the torque tables are laid out, which knowledge articles you can trust and which ones you can't. That's where the quality comes from, and it's the part I don't want anyone else to own. If a vendor or a partner learns it, they learn it on our money and then they leave with it.
[00:12:28] Marcus Webb: A partner leaves the code behind, though. That's what the handover is for.
[00:12:33] Luis Moreno: They leave the code. They don't leave the judgment. Every time the manuals change, every time a new model year comes out, somebody has to know why the retrieval was tuned the way it was. If that's a partner, we're buying them back every year. And the same goes for the evaluation. If someone else builds it and someone else tests it, we don't actually know whether the answers are good.
[00:12:56] Elena Park: And the second thing?
[00:12:58] Luis Moreno: We're not starting from zero. The ingest spike my team ran last month is a working prototype on our current service manuals. It pulls the right section, cites the page and the revision, and we already know where it breaks, which is the tables that run across two pages. A partner would spend their first two months rebuilding what we already have.
[00:13:17] Elena Park: So you're saying in-house is faster, not slower.
[00:13:20] Luis Moreno: Faster to a pilot, yes. A vendor is faster to a demo. A partner is faster to a contract. My team is faster to a pilot, because we'd be extending something that already runs on our manuals, not learning what a skid-steer is.
[00:13:34] Marcus Webb: Okay, let me push on that, because this is where I get nervous. How many people do you actually have, Luis? Your team is also carrying the warranty forecasting models and the parts demand work, and I don't want either of those to slip because everyone's excited about the AI thing.
[00:13:51] Luis Moreno: That's fair. Today it's nine people, and five of them are on forecasting and parts, and they stay there. I can't do this with four. I'll need more engineers for the build, some contractors and a couple of permanent hires, and the contractors work inside our account, under my team, on our backlog. I have a number. I'd rather you see it before this room does.
[00:14:12] Elena Park: That's for the executive session. Marcus, you'll have it today.
[00:14:16] Marcus Webb: Fine. But I want it on the record that capacity is my concern with this option, not the technology.
[00:14:22] Elena Park: It's on the record. Priya, what still worries you?
[00:14:26] Priya Nair: Operations. Data science teams are good at building things. They are not, traditionally, good at being paged at two in the morning. If this is down on a Saturday morning, which is the busiest time in a dealer service bay, somebody has to pick up, and that somebody can't be a data scientist who's also on a forecasting deadline.
[00:14:44] Luis Moreno: Agreed. We are not an operations team and I don't want to pretend we are.
[00:14:50] Priya Nair: So my condition is a shared on-call. My cloud operations team runs the AWS account, the networking, the identity, the monitoring and the first page. Luis's team is second line for anything about the answers. And we keep the moving parts small. We're not hosting models ourselves. The agent runtime would be Bedrock AgentCore, which is managed, so on-call is for our code and our content, not for servers. It's newer than I'd like, but it runs in our account.
[00:15:15] Elena Park: Luis, can you live with that?
[00:15:18] Luis Moreno: Happily. I'd rather spend my people on making it right than on making it run.
[00:15:23] Elena Park: What about the vendors? David, you liked the demos.
[00:15:26] David Okafor: The vendor demos were good, I'll say that. The one with the parts lookup was slick.
[00:15:32] Priya Nair: They were slick. Slick is not the problem we have. Both vendors we talked to want to ingest our service manuals into their own environment. So our manuals, which are proprietary, and some of which have engineering content we don't publish outside the dealer network, sit with someone else. Grace has views on that.
[00:15:49] Grace Liu: I do. The contracts we saw had pretty broad rights to use customer content to improve their service. We could negotiate that down, but it'd be a fight, and I'm not sure we'd win it at our volume. The same goes for dealer conversations. If we build it ourselves, the conversation logs never leave our account. That's the cleanest answer I can give a dealer's lawyer.
[00:16:10] Priya Nair: Then pricing. The vendors charge per seat, per technician per month, and at full network scale that's more than building it ourselves by a lot. With our own build we pay for usage, per conversation, and we can see that cost and cap it ourselves. And lock-in. With a vendor, their roadmap is our roadmap. If we decide that the assistant must never generate a torque value on its own, which I think we're going to decide in about fifteen minutes, I need to be able to enforce that. With a vendor I'm filing a feature request.
[00:16:41] Hannah Brandt: From the dealer side, one thing I'd add. Dealers already log into Bobcat Direct for everything. If we bring in a vendor, there's a real chance it's another login, another look and feel. Dealers hate that. The council chair told me they log into something like eleven different manufacturer portals, across brands.
[00:16:58] Priya Nair: Right, and built in-house it lives inside our portal, behind our sign-in. We'll get to that.
[00:17:03] Marcus Webb: And we're not locked into a model vendor either.
[00:17:07] Luis Moreno: No. We can switch the underlying model without rebuilding anything. That matters, because the models are changing every few months.
[00:17:13] Grace Liu: And I want log retention defined before the pilot, not after. Not today, but before.
[00:17:19] Priya Nair: Yes.
[00:17:20] Elena Park: Okay. Let me state it so we have it on the record. So the decision is that we build Service.AI in-house, with Luis's Global Data Science team, in our own AWS account, and we do not buy a vendor product or outsource the build to an integration partner. The reasons are that we keep ownership of our service content and of the evaluation, dealer data stays in our account, Luis's team already has working prototypes on our service manuals so it's the fastest way to a pilot, we avoid vendor lock-in, and we control cost per conversation ourselves. The open question is capacity, and that gets answered in the executive session today, along with Priya's shared on-call. Anybody disagree?
[00:17:57] Marcus Webb: No, as long as the capacity answer is real.
[00:18:00] Priya Nair: It will be.
[00:18:02] David Okafor: No objection.
[00:18:04] Elena Park: Good. Moving on. David, you and Luis on data readiness.

## [S04] Data readiness: service manuals and knowledge articles

[00:18:09] David Okafor: Okay. So this is the part that keeps me up more than the AI part, honestly. The assistant is only as good as what it's reading. Let me give the good news first. For current-production machines, the compact track loaders, skid-steers, mini excavators, the service manuals are in good shape. They're structured, they're in the content management system, they have revision numbers, and the torque tables and hydraulic specs are in proper tables, not pictures.
[00:18:40] Luis Moreno: We tested that in the ingest spike last month. On current-production manuals, the extraction of spec tables was clean on something like ninety-five percent of the pages we sampled. The misses were mostly tables that run across two pages.
[00:18:57] David Okafor: The bad news is everything older. Pre-2015 serial ranges, and some of the attachments. My worry is the older machines, the pre-2015 serial ranges, where the manuals are scanned PDFs and a lot of the hydraulic schematics are barely readable. And those are exactly the machines that come in with weird problems, because they're old.
[00:19:20] Marcus Webb: How much of the fleet in the field is pre-2015?
[00:19:25] David Okafor: In terms of service visits, it's around thirty percent. So it's not a rounding error.
[00:19:33] Elena Park: Hmm.
[00:19:34] Luis Moreno: We can OCR them. The text is fine. The tables and the schematics are the problem. And I would not trust a torque value pulled out of an OCR'd scan without a human checking it.
[00:19:49] David Okafor: Then the knowledge articles. Tomás, jump in here, it's your team that writes most of them.
[00:19:57] Tomás Rivera: Yeah. So we have something like nine thousand knowledge articles. Some are great, written last year, reviewed. Some were written in 2012 by someone who left, for a machine we stopped making, and they're still searchable. We don't have a good retirement process. Nobody's job is to retire articles.
[00:20:18] Hannah Brandt: Dealers know this, by the way. Some techs have told the council they don't trust the articles at all, they just call.
[00:20:28] Tomás Rivera: Which, then they call us, and we read them the article. [laughs] I'm only half joking.
[00:20:35] Luis Moreno: What we found when we sampled, about a fifth of the articles we looked at had at least one thing that conflicts with the current manual. Usually a part number that's been superseded, sometimes a procedure step that changed.
[00:20:52] Priya Nair: And the problem with putting those in front of an assistant is it'll find the stale article, confidently, and cite it. The citation makes it look more trustworthy, not less.
[00:21:05] Grace Liu: That's a liability point too. If we're citing our own article and the article is wrong, that's on us.
[00:21:14] David Okafor: So my proposal, and it's a bit different from what's in the memo, because the memo said we'd include all current articles. I want to be more conservative.
[00:21:26] Elena Park: Go ahead.
[00:21:28] David Okafor: Pilot covers only current-production models where the manual is in the structured system. Older machines are out of scope for the pilot, and the assistant says so if asked. And for articles, anything that hasn't been reviewed in the last twenty-four months doesn't go into the index unless someone on Tomás's team re-validates it.
[00:21:51] Tomás Rivera: Who's going to re-validate? That's my team, and my team is on the phones.
[00:21:58] David Okafor: I know. We'll talk about resourcing.
[00:22:01] Tomás Rivera: I want that noted. I'm not against it, I just don't have spare people sitting around.
[00:22:09] Elena Park: Noted. We'll get to staffing. Marcus, is the narrower scope a problem for the ROI?
[00:22:16] Marcus Webb: For the pilot, no. If anything it makes the pilot cleaner. For full rollout, yes, the older fleet is where the repeat repairs are, I'd bet. So I don't want this to become permanent.
[00:22:31] David Okafor: It's not permanent. It's a sequencing call. We fix the older manuals in a second wave, and we use the pilot to figure out how much it's worth.
[00:22:43] Luis Moreno: And the pilot logs will tell us which older models people ask about most. We fix those first instead of all of them.
[00:22:54] Elena Park: I like that. That's a much better way to prioritize than whatever we'd guess. Okay, let me state it. The pilot will cover only current-production models with structured, current manuals, and any knowledge article that hasn't been reviewed in the last twenty-four months stays out of the index until someone re-validates it. David, I need you to own a content readiness audit for the pilot models, what's in, what's out, and the list of articles that need re-validation.
[00:23:26] David Okafor: Yes. I'll pair with Luis on the sampling.
[00:23:30] Priya Nair: Can I add the French thing here? Because it's a content thing.
[00:23:36] Elena Park: Quickly.
[00:23:38] Priya Nair: The French manuals lag the English ones. For some models, by a full revision. So if we did French in the pilot, we'd be serving older content in French than in English for the same machine.
[00:23:54] Hannah Brandt: Which the Quebec dealers would notice in about a day.
[00:23:59] Priya Nair: Right. So it's another reason for English first.
[00:24:03] Elena Park: We'll lock that in under pilot scope. Okay, safety. This is the big one, so let's take our time.

## [S05] Safety, hallucination risk and guardrails

[00:24:12] Elena Park: Luis, you wrote the safety section of the pre-read. Start there.
[00:24:17] Luis Moreno: Okay. So let me be blunt about what these systems do wrong, because I think the demos make people optimistic. They're very good at sounding right. They're less good at being right about specific numbers. And in our world the specific numbers are the dangerous part. Torque specs on wheel nuts, on the boom pivot pins, hydraulic relief pressures, charge pressures, accumulator pre-charge. If a tech torques a wheel nut to the wrong value, a wheel can come off. If a tech sets a relief valve wrong, a hose can let go.
[00:24:55] David Okafor: And a hose letting go at, what, three thousand PSI, that's an injection injury. That's not a warranty claim, that's a hospital.
[00:25:05] Luis Moreno: Exactly. So the failure mode I lose sleep over is the model blending two model years and giving a torque value that's off by twenty percent, delivered in a perfectly confident sentence. That isn't hypothetical. In our spike we saw it. We asked about a pivot pin torque on a loader where the spec changed between two model years, and the answer was a number that didn't appear in either manual. It was kind of in between.
[00:25:37] Marcus Webb: It averaged them?
[00:25:40] Luis Moreno: Not literally, but effectively. It saw two numbers and produced a plausible third one.
[00:25:46] Hannah Brandt: That's terrifying.
[00:25:48] Luis Moreno: It is. And it's fixable, but only if we design for it, not if we hope for it.
[00:25:57] Priya Nair: So this is why I said the guardrails have to be ours. What we've designed, and we tested a version of it, is that numeric specifications are never generated. The assistant can explain a procedure in its own words, but any torque, pressure, fluid capacity, clearance, anything with a unit on it, has to come out of the manual as a direct quote, with the manual title, the page, and the revision. And it has to match the model and serial range the tech gave it.
[00:26:32] Luis Moreno: And if it can't find an exact match, it says it can't. It doesn't approximate.
[00:26:40] David Okafor: What does the tech see in that case?
[00:26:44] Priya Nair: Something like, I don't have a verified value for that model and serial range, here's the manual section to check, or tap here to reach Technical Support. Which is Tomás.
[00:26:57] Tomás Rivera: Which is me. [laughs] Okay, so this is where I want to spend a minute, because the escalation path is the part nobody puts in the slides.
[00:27:09] Elena Park: Go.
[00:27:11] Tomás Rivera: If the tool hands off to us, the handoff has to carry the context. The model, the serial, the fault code, what the tech already asked and what the tool already said. If my agent picks up and has to start from "what machine are you working on," the tech's going to hang up and never use the tool again. I've seen it with the chatbot on the parts site.
[00:27:40] Hannah Brandt: Oh, the parts chatbot. Don't remind the dealers about the parts chatbot.
[00:27:46] Marcus Webb: [crosstalk] What was the problem with that one?
[00:27:50] Hannah Brandt: It couldn't hand off. It just looped.
[00:27:54] Tomás Rivera: So I want the handoff to be a warm transfer, with the transcript, into a queue my team can see. Not an email. Not a ticket that sits.
[00:28:07] Priya Nair: That's doable. The conversation's already structured, we can pass it to the case system.
[00:28:13] Elena Park: Tomás, do you want to own the escalation design? With Priya's team on the build side.
[00:28:21] Tomás Rivera: Yes. I'll own the process and the queue. Priya owns the plumbing.
[00:28:27] Grace Liu: Can I ask, on the refusals, when it says I don't have a verified value. Is there a disclaimer every time it gives a number? Because from a liability point of view I'd want that.
[00:28:42] Luis Moreno: I'd push back on a disclaimer on every answer. People stop reading disclaimers after the second one. I'd rather the citation be the disclaimer. Every number has a source and a revision, and the tech can tap through to the page.
[00:29:00] Grace Liu: I can live with the citation being primary, but I want the general disclaimer in the terms and at sign-in. We'll talk about it under legal.
[00:29:11] Elena Park: What about guardrails beyond the numbers? Off-topic stuff, people asking it things it shouldn't answer?
[00:29:18] Priya Nair: Standard guardrails, content filters, it only answers service questions about our machines. If someone asks it about a competitor's machine or asks it to write a poem, it declines. We'll also block things like how to bypass a safety interlock. That one actually matters, techs do get asked by owners to disable seat bar sensors.
[00:29:41] David Okafor: They do. And the answer has to be no, every time.
[00:29:47] Luis Moreno: And the eval. I want to be specific. Before the pilot, we build a test set of about three hundred real questions, taken from Tomás's call logs and the dealer portal search logs, with answers checked by senior techs. And a red-team set specifically for torque and pressure questions, including the nasty ones where the spec changed between years. The bar on that red-team set is zero ungrounded numbers. Not one percent. Zero.
[00:30:17] Marcus Webb: Is zero realistic?
[00:30:20] Luis Moreno: For ungrounded numbers, with the design Priya described, yes. Because the system doesn't generate them, it quotes them. If it quotes the wrong row of a table, that's a different error, and we'll measure that too, and the bar there is also very close to zero. But the made-up number, that has to be zero, or we don't launch.
[00:30:45] Elena Park: Okay. I want this one stated very clearly. Decision then: Service.AI never generates a torque, pressure, or fluid capacity value on its own; it quotes the manual with the page and revision, and if it can't find one it says so and hands off to Technical Support. That's a hard rule, not a tuning parameter. Is everyone okay with that?
[00:31:10] David Okafor: Yes.
[00:31:11] Priya Nair: Yes, and I'd say any specification with a unit, not only those three.
[00:31:18] Elena Park: Fine, any specification with a unit. Luis, you'll own the evaluation set and the red-team set.
[00:31:25] Luis Moreno: Yes.
[00:31:27] Marcus Webb: One question. What happens when it's wrong anyway? Because it will be, at some point.
[00:31:34] Luis Moreno: Then we need a way for the tech to flag it in one tap, and a way for us to see it within a day. Every flag gets reviewed. And during the pilot, a sample of all answers, not just the flagged ones, gets reviewed by a senior tech every week.
[00:31:56] Tomás Rivera: My senior people again.
[00:31:58] Luis Moreno: Some of them, yes. Sorry, Tomás.
[00:32:02] Tomás Rivera: I'm keeping a list.
[00:32:05] Elena Park: [laughs] Keep the list. It's going to matter. Okay, Grace, legal.

## [S06] Legal liability and dealer terms

[00:32:10] Grace Liu: Thanks. I'll try to be short, though it's not my natural state. [laughs] Three things. Liability, dealer terms, and logs.
[00:32:19] Grace Liu: On liability. Today, if a technician follows the published service manual and something goes wrong, the question is whether the manual was right and whether the tech followed it. With Service.AI there's a third question, which is whether our tool told the tech something the manual didn't say. That's new exposure, and it's exposure that sits with us, not the dealer. The design Priya and Luis just described, where numbers are quoted not generated, helps a lot. It means in most cases the answer to the third question is, the tool showed you the manual.
[00:32:59] David Okafor: Does that hold up? Legally, I mean.
[00:33:03] Grace Liu: It holds up much better than the alternative. I'm not going to promise anything in a transcript.
[00:33:11] Marcus Webb: Wise.
[00:33:12] Grace Liu: On dealer terms. The current dealer agreement covers access to service information through Bobcat Direct. It doesn't contemplate an AI assistant giving answers. I don't want to reopen the whole dealer agreement for a pilot, that would take a year. What I want is a short pilot addendum. It says Service.AI is a reference aid, the technician remains responsible for following the published procedure and for their own professional judgment, here's how we handle data from your conversations, and either side can end the pilot on short notice.
[00:33:48] Hannah Brandt: How long is short? Dealers are going to read the whole thing, the big ones have their own lawyers.
[00:33:57] Grace Liu: Two pages. I'm aiming for two pages.
[00:34:01] Hannah Brandt: Two pages they'll sign. Ten pages they'll send to their lawyer and we lose a month.
[00:34:09] Grace Liu: Two pages. And then the data piece. The conversations will include dealer information, technician names, customer machine serial numbers, sometimes customer names if a tech types them in. We need to say what we keep, for how long, and what we use it for. I want retention set before go-live. My starting position is we keep conversation logs for twelve months for quality and safety review, de-identified for analytics, and we do not use dealer conversations to train any third-party model.
[00:34:42] Priya Nair: That's consistent with the platform setup. Nothing leaves our account for training.
[00:34:48] Luis Moreno: Twelve months works for us. I'd want at least the pilot period plus six months to do a proper analysis anyway.
[00:34:58] Grace Liu: Good. And the disclaimer I mentioned. One line at sign-in and in the terms. Not on every answer. Luis, you win that one.
[00:35:08] Luis Moreno: Thank you.
[00:35:10] Elena Park: Is there anything that would stop us from launching in early summer from your side?
[00:35:17] Grace Liu: Only if dealers won't sign. And Hannah's probably better placed to answer that than me.
[00:35:25] Hannah Brandt: The pilot dealers will sign. We're picking dealers who've asked for this. The question is the second wave.
[00:35:33] Elena Park: Second wave is a later problem. Okay, so let's be explicit. No dealer goes live until they've signed the pilot addendum to the dealer agreement, and that addendum says plainly that Service.AI is a reference aid and the technician remains responsible for following the published procedure. Grace drafts it. Hannah, your team gets the signatures.
[00:35:56] Hannah Brandt: Yes.
[00:35:58] Grace Liu: I'll have a draft in three weeks. Hannah, I'll want the council chair to read it before it goes out.
[00:36:07] Hannah Brandt: She'll be thrilled. Honestly, she will. She asked to be involved.
[00:36:13] Marcus Webb: Grace, one thing. Insurance. Do we need to call the broker?
[00:36:18] Grace Liu: I've already asked. Our product liability policy probably covers it, but I want it in writing, and I'll have the answer before the readiness review.
[00:36:29] Elena Park: Good. Add that to Grace's list. Next, sign-in and cost. Priya.

## [S07] Dealer sign-in through Bobcat Direct and cost per conversation

[00:36:35] Priya Nair: Okay. Sign-in first, it's the easy one. Every dealer technician who'd use this already has a Bobcat Direct account. Bobcat Direct already handles their sign-in, through our identity provider, and it already knows which dealer they belong to and what their role is. Service technician, service manager, parts counter, and so on. So Service.AI lives inside Bobcat Direct, behind the same sign-in. No new account, no new password.
[00:37:03] Hannah Brandt: Thank you. That's the single biggest thing for dealers.
[00:37:08] Priya Nair: And it matters for control, too. If a technician leaves the dealership, the dealer's admin turns off their Bobcat Direct account, and they lose Service.AI the same moment. We don't maintain a separate user list.
[00:37:23] Grace Liu: And we know who asked what. Which is the logs point.
[00:37:29] Priya Nair: Right, every conversation is tied to a real user and a real dealer.
[00:37:35] David Okafor: What about the techs who share a login? Because some dealers, I'm not going to name names, have one login on a shop tablet that everyone uses.
[00:37:47] Hannah Brandt: More than some. [laughs]
[00:37:50] Priya Nair: Then for the pilot, we require named accounts. Shared logins don't get Service.AI. It's part of the pilot terms.
[00:37:59] Hannah Brandt: Dealers will grumble about that, but the pilot dealers will do it. And honestly, it helps us. We've wanted them off shared logins for years.
[00:38:10] Grace Liu: I'll put it in the addendum.
[00:38:13] Elena Park: Okay, let me lock that. Sign-in goes through Bobcat Direct, period; no separate accounts, no shared logins, and access follows the dealer's existing roles in the portal. Priya, you'll own the integration plan with the portal team.
[00:38:29] Priya Nair: Yes. Now cost per conversation. This is the number that moved.
[00:38:35] Marcus Webb: Up or down?
[00:38:37] Priya Nair: Up a bit. The memo said eighteen to twenty-five cents per conversation. After the spike, I'm at twenty-two to thirty-five cents. Two reasons. Technicians ask longer, back-and-forth questions than we modeled, the average conversation was about seven turns, not four. And the citation checking, the step that makes sure every number is quoted from the manual, adds a second pass on every answer. That's the safety design costing money, which, I'd say, is money well spent.
[00:39:09] Marcus Webb: What does that look like at pilot volume?
[00:39:13] Priya Nair: At pilot volume it's tiny. Call it a hundred and eighty technicians, maybe three conversations a day on the days they use it, it's low thousands of dollars a month. It's not the pilot I'm worried about. It's full network scale, and it's the tail. One dealer with a broken integration, or a session that gets stuck in a loop, and you get a spike.
[00:39:40] Marcus Webb: So I want a cap. A hard monthly cap, with alerts before we hit it. Not a dashboard someone looks at on Fridays.
[00:39:51] Priya Nair: Yes. The platform meters cost per conversation, so we can alert per dealer and overall, and we can set a ceiling where it degrades gracefully. It tells the tech it's unavailable and points them to the manual search and Technical Support.
[00:40:08] Tomás Rivera: Which, again, is us.
[00:40:11] Priya Nair: Which, again, is Tomás. [laughs] We'd set the ceiling high enough that we never hit it in normal use.
[00:40:20] Luis Moreno: And I'd like cost per resolved question, not just cost per conversation. If a cheaper conversation doesn't answer the question, it's not cheaper.
[00:40:30] Marcus Webb: I like that. Cost per resolved question. What's resolved?
[00:40:35] Luis Moreno: The tech marks it resolved, or the tech doesn't escalate and doesn't come back on the same machine within a day. We can argue about the definition, but we'll have one before launch.
[00:40:49] Marcus Webb: Okay. Priya, I want the full cost model, per conversation, per resolved question, at pilot and full-network scale, with the cap and the alerting, in two weeks. Content work broken out separately, like we said.
[00:41:05] Priya Nair: Two weeks. Fine.
[00:41:07] Hannah Brandt: Can I ask a slightly different cost question? Who pays? Are dealers paying for this?
[00:41:14] Elena Park: Good question, and it's not today's question. Hannah's team will bring pricing options to the VP staff meeting, and nothing about pricing goes to dealers until we've decided.
[00:41:27] Hannah Brandt: That's right. I'll be careful with the council chair on that.
[00:41:32] Marcus Webb: Please don't let anybody float a number to a dealer.
[00:41:37] Hannah Brandt: Nobody's floating numbers.

## [S08] Technical Support impact and escalation capacity

[00:41:40] Marcus Webb: Okay, while we're on money, I have to ask the obvious one, and I'd rather ask it here than have someone ask it in the hallway. If this works, and the techs stop calling Technical Support for the routine stuff, what does that mean for Tier-1 headcount in the contact center? Because the memo has a deflection assumption in it, and a deflection assumption is a headcount assumption whether we say it or not.
[00:42:10] Elena Park: Marcus, I'm going to take that to executive session. It's a fair question and it deserves a proper conversation, but not in this forum and not on a recorded transcript.
[00:42:24] Marcus Webb: Understood. I'm fine with that.
[00:42:27] Tomás Rivera: Can I just, I mean, it's my team. I'd like to understand what's being—
[00:42:34] Elena Park: Tomás, I hear you, and I mean that. You'll be part of that conversation at the right time, and nothing that affects your team will be decided without you hearing it directly from me. But not today.
[00:42:50] Tomás Rivera: Okay. I'll just say for the record, my people read the same news everyone does. They know what an AI assistant for technicians might mean for them. The sooner there's a clear message, the better, whatever it is.
[00:43:06] Elena Park: That's heard, and it's fair. Let's stay on what's in scope for this group. What does the pilot need from Technical Support?
[00:43:16] Tomás Rivera: Okay. So, for the pilot, the thing I'd actually ask for is the opposite of fewer people. In the first weeks of a pilot, you get more contacts, not fewer. The techs try the tool, it says I don't have a verified value, and it sends them to us. And it's sending us the hard questions, the ones the tool couldn't answer, which take my people longer. If the pilot pushes the hard questions to us all at once, my escalation queue on a Monday morning goes from twenty minutes to over an hour, and that's the moment a dealer gives up on the tool.
[00:43:59] David Okafor: That's a really good point. The first impression is the escalation.
[00:44:05] Tomás Rivera: The first impression is the escalation. So I'd want a small dedicated escalation desk for pilot dealers, senior people, with a target pick-up time. Fifteen minutes during dealer business hours.
[00:44:18] Priya Nair: And they see the full conversation when they pick up.
[00:44:23] Tomás Rivera: And they see the full conversation. Yes.
[00:44:27] Marcus Webb: How big is a small desk?
[00:44:30] Tomás Rivera: For twelve dealers? A handful of my senior agents across the shift. It's not new hiring, but I'd need to backfill some of their regular load.
[00:44:42] Elena Park: Let's capture that as part of the escalation design you're already owning. Bring the staffing ask with it, and we'll fund the backfill for the pilot period.
[00:44:54] Marcus Webb: For the pilot period. I want to be clear that's a pilot cost.
[00:45:00] Elena Park: For the pilot period. Okay. Thank you, Tomás. Genuinely.

## [S09] Pilot scope and success metrics

[00:45:05] Elena Park: Okay. Pilot scope. Hannah, you and David.
[00:45:09] Hannah Brandt: So the memo proposed ten to fifteen dealers. My recommendation is twelve, six in the Midwest and six in the Southeast. Why those two regions. The Midwest has our densest dealer network and a lot of ag and construction mix, so we'll see variety. The Southeast has a lot of rental and landscape customers, high hours on machines, high service volume. Both are English-speaking, and both have territory managers who are, frankly, the ones I trust most to run a pilot without drama.
[00:45:43] David Okafor: And I'd add, both regions have a decent mix of big multi-rooftop dealers and single-store dealers. I didn't want twelve flagships. If it only works at the flagships, we haven't learned much.
[00:45:57] Marcus Webb: How many technicians is that?
[00:46:01] Hannah Brandt: Around a hundred and eighty, depending on which dealers say yes.
[00:46:06] Elena Park: Do you have names?
[00:46:09] Hannah Brandt: I have a shortlist. I'd rather not read it out yet because I haven't talked to all of them, and the last thing I want is a dealer hearing from someone else that they're in or out. I'll bring the confirmed list to the VP staff meeting next week with David.
[00:46:31] Elena Park: That's fine. Shortlist to the VP staff meeting.
[00:46:35] Luis Moreno: Can I ask for one thing on the selection? I want a few comparison dealers. Similar dealers in the same regions who don't get the tool, so we have something to compare against. Otherwise the seasonality will eat us alive. Time-to-diagnose goes up every spring regardless.
[00:46:55] Hannah Brandt: Comparison dealers won't know they're comparison dealers?
[00:46:59] Luis Moreno: They don't need to do anything. We just look at their warranty and labor data, which we already get.
[00:47:07] Marcus Webb: That's the baseline I asked for, too. I'm happy.
[00:47:12] Elena Park: Okay. Duration. The memo says ninety days.
[00:47:16] David Okafor: Ninety days. Long enough for the novelty to wear off, short enough that we can decide before the end of the year.
[00:47:26] Elena Park: Language. I think we already settled this but let's say it. English first, and French comes in phase two, after the pilot, once the French manuals are in the same shape as the English ones. Priya, that's driven by the content lag you described.
[00:47:45] Priya Nair: Yes.
[00:47:46] Hannah Brandt: The Quebec dealers will ask, so I'd like to be able to tell them it's coming. Not a date. Just that it's coming.
[00:47:57] Elena Park: You can tell them it's planned for phase two. No date.
[00:48:02] Hannah Brandt: Good.
[00:48:04] Elena Park: Success metrics. Luis.
[00:48:06] Luis Moreno: So I'd propose a short list, because long lists of metrics mean nobody's accountable for any of them. One, time-to-diagnose for pilot dealers versus comparison dealers. The memo says twenty percent. I'd set the success bar at fifteen and hope for twenty. Two, adoption. Sixty percent of pilot technicians using it at least once a week by the end of the pilot. If they don't use it, nothing else matters. Three, safety. Zero ungrounded torque or pressure values in the weekly audit sample. That's a gate, not a target. Four, technician satisfaction, a simple rating on answers, I'd want four out of five or better on average. And five, I'd track but not gate on repeat repairs, because ninety days is too short to see it properly.
[00:48:58] Marcus Webb: I'd add cost per resolved question as a tracked metric. Not a gate, but I want to see it.
[00:49:07] Luis Moreno: Done.
[00:49:09] Tomás Rivera: And escalation pick-up time. If we miss fifteen minutes regularly, that's a pilot problem, not a Technical Support problem, and I want it on the scorecard so it gets fixed.
[00:49:22] Luis Moreno: Yes, I'll add it.
[00:49:25] David Okafor: And tenure, the cut Marcus asked for earlier.
[00:49:29] Luis Moreno: Already on my list.
[00:49:32] Elena Park: Okay, let me say it as a decision so it's on the record. So the success bar for the pilot is a fifteen percent drop in time-to-diagnose against comparison dealers, sixty percent of pilot technicians using it weekly, and zero ungrounded torque or pressure values in the audit sample. Satisfaction, cost per resolved question, escalation pick-up time and repeat repairs are tracked. Luis owns the scorecard.
[00:49:59] Luis Moreno: Got it.
[00:50:01] Marcus Webb: And what happens if we trip the safety gate? If we find an ungrounded number in week three?
[00:50:10] Luis Moreno: We pause. Not the whole pilot necessarily, but that capability, until we know why.
[00:50:16] Elena Park: Agreed, that's the right instinct. Pause first, explain second.

## [S10] Go/no-go decision and conditions

[00:50:21] Elena Park: Okay. We're at the part I've been waiting for. Before I ask for the decision, let me play back the conditions I've heard, because I don't want us to vote on a vibe. Condition one, safety. Luis's evaluation set and red-team set pass, with zero ungrounded numeric specifications, before any dealer goes live. Condition two, legal. The pilot addendum is drafted, reviewed by the dealer council chair, and signed by every pilot dealer, and Grace has the insurance answer in writing. Condition three, Technical Support. Tomás's escalation desk is staffed and the warm handoff works end to end, with the conversation attached. Condition four, cost. Priya's cost model is approved by Marcus, with the hard cap and alerting live. Did I miss anything?
[00:51:11] Priya Nair: Security review. We'll do the standard security review on the platform setup and the portal integration. I'd make that a condition too, it's not optional anyway.
[00:51:23] Elena Park: Fine, that's condition five. Security review passed. Anything else?
[00:51:28] David Okafor: Content audit. If the content readiness audit says we don't have enough clean content for twelve dealers' worth of machines, we shouldn't launch.
[00:51:38] Elena Park: Good. I'll fold that into condition one, the safety gate, because it's the same question really. Is what it's reading trustworthy.
[00:51:48] Luis Moreno: That works. The eval would catch it anyway, but I'd rather know earlier.
[00:51:54] Marcus Webb: Can I say something slightly off-topic before we vote?
[00:51:59] Elena Park: Briefly.
[00:52:01] Marcus Webb: The last time this company did a big digital thing for dealers, the warranty claims portal rewrite, we had a beautiful steering committee, we had conditions, and then we launched on the date anyway because the date had been announced at the dealer meeting. And the conditions quietly became, um, aspirations. I'm not going to vote for a pilot with a date that's been told to dealers before the conditions are met.
[00:52:30] Hannah Brandt: I was there for that one. He's not wrong.
[00:52:35] Elena Park: He's not wrong. So let's make it structural. The launch date is a target, not a promise. Hannah, nothing goes to the pilot dealers with a hard date until the readiness review has passed.
[00:52:50] Hannah Brandt: I can work with a target season. I'll tell them early summer.
[00:52:56] Elena Park: Early summer. And the readiness review is the gate. I'll schedule it for May fourteenth, this group, and we check every condition. If any condition isn't met, the launch moves, and I'll be the one to tell the CEO.
[00:53:13] Marcus Webb: Okay. That I can vote for.
[00:53:16] Elena Park: Okay. Then let me go around. I want a yes, a no, or a yes-with-something. Marcus.
[00:53:24] Marcus Webb: Yes, with the conditions, with the baseline done by my team, and with the staffing numbers for Luis's team coming through me.
[00:53:34] Elena Park: Priya.
[00:53:36] Priya Nair: Yes.
[00:53:37] Elena Park: David.
[00:53:39] David Okafor: Yes. It's overdue, honestly.
[00:53:42] Elena Park: Hannah.
[00:53:43] Hannah Brandt: Yes. The dealers want this. Let's not make them wait for the perfect version.
[00:53:50] Elena Park: Luis.
[00:53:51] Luis Moreno: Yes, as long as the safety gate is real. If it's real, yes.
[00:53:58] Elena Park: It's real. Grace.
[00:54:00] Grace Liu: Yes, subject to the addendum. I'm comfortable.
[00:54:04] Elena Park: Tomás.
[00:54:06] Tomás Rivera: Yes. With the escalation desk. And, you know, the other conversation.
[00:54:11] Elena Park: Understood, and noted. Okay. So the decision is a conditional go: we fund a ninety-day Service.AI pilot with twelve dealers in the Midwest and Southeast, English only, targeting an early summer launch, subject to the five conditions we just walked through. The May fourteenth readiness review is the gate, and if a condition isn't met, the launch moves. Thank you, everyone. That's a real decision.
[00:54:39] David Okafor: Can we write down the target date anyway, internally? The project team needs something to plan to.
[00:54:47] Elena Park: Internally, plan to June first. Externally, early summer.
[00:54:51] Luis Moreno: June first works for my team if the extra engineers are on board by the end of the month.
[00:55:00] Marcus Webb: Then we settle the numbers in the executive session, and I'll turn the approvals around in a week.
[00:55:08] Luis Moreno: Deal.
[00:55:09] Hannah Brandt: Sorry, one more question on the pilot. What happens at day ninety? Do the dealers just lose it?
[00:55:18] Elena Park: Good question. We'll decide that well before day ninety. The default is the pilot dealers keep access while we decide on the second wave. I don't want to take a tool away from a dealer who's using it.
[00:55:34] Luis Moreno: That also helps my analysis. If people stop using it the moment they know it's going away, it muddies the last few weeks.
[00:55:44] Elena Park: Okay. Let's do owners and dates. I'll read them out and you shout if I've got it wrong.

## [S11] Owners, due dates and close

[00:55:53] Elena Park: Priya, you own the architecture and security review of the platform setup, due April second.
[00:56:00] Priya Nair: April second. Yes.
[00:56:02] Elena Park: Priya, you also own the cost model, per conversation and per resolved question, with the hard cap and alerting, to Marcus by March twenty-sixth.
[00:56:13] Priya Nair: Yes.
[00:56:15] Elena Park: And Priya, the Bobcat Direct sign-in integration plan with the portal team, due April ninth.
[00:56:22] Priya Nair: That's three for me. Fine. April ninth.
[00:56:26] Marcus Webb: Four, if you count the cloud commitment.
[00:56:30] Priya Nair: The cloud commitment is yours once I send it, Marcus. [laughs]
[00:56:36] Elena Park: David, the content readiness audit for the pilot models, with Luis on sampling, due April ninth.
[00:56:44] David Okafor: April ninth.
[00:56:46] Elena Park: Luis, the evaluation set of three hundred real technician questions, the torque and pressure red-team set, and the pilot scorecard, due April sixteenth.
[00:56:56] Luis Moreno: April sixteenth for the sets. The scorecard I can have earlier, but let's say the same date.
[00:57:04] Elena Park: Grace, the two-page pilot addendum, reviewed by the council chair, due April second. Grace, also the insurance answer in writing before the May fourteenth readiness review.
[00:57:16] Grace Liu: Yes, both.
[00:57:18] Elena Park: Tomás, the escalation design, the warm handoff and the pilot escalation desk, with the staffing ask, due April ninth.
[00:57:27] Tomás Rivera: April ninth. Okay.
[00:57:29] Elena Park: Hannah, the confirmed pilot dealer list and the pricing options to the VP staff meeting on March nineteenth.
[00:57:37] Hannah Brandt: Nineteenth, yes. Both.
[00:57:40] Elena Park: Marcus, the warranty and repeat-repair baseline for pilot and comparison dealers, done by your team, due April second.
[00:57:48] Marcus Webb: April second is tight for the comparison dealers, but okay, April second.
[00:57:54] Elena Park: And I'll own the readiness review on May fourteenth, and I'll send the decision summary to the CEO today.
[00:58:03] Grace Liu: Do we want to send something to the wider leadership group? People know this meeting was happening.
[00:58:11] Elena Park: A short note, yes. Conditional go, pilot, conditions. I'll draft it. No dealer names, no dates.
[00:58:18] Hannah Brandt: Thank you.
[00:58:20] Elena Park: Anything else before we close?
[00:58:24] Luis Moreno: Just a small thing. Can we get the test set questions from Tomás's call logs this week? My team needs a head start.
[00:58:34] Tomás Rivera: I'll have someone pull last quarter's call notes. We'll need to strip customer names first.
[00:58:41] Grace Liu: Please do strip them.
[00:58:44] Elena Park: Good. Okay, thank you, everyone. This is the most real this has felt in six weeks. Marcus, Priya, please stay on for the executive session. Everyone else, thank you, and Tomás, I know today wasn't easy.
[00:59:00] Tomás Rivera: It's fine. Thanks, Elena.
[00:59:02] [Recording ends]
