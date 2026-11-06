---
doc_id: D5
title: GDS working session — Service.AI ideas
doc_type: transcript
date: 2026-03-24
classification: senior_director
meeting_id: M5
attendees: Luis Moreno; Ana Costa; Tomás Rivera
---

[00:00:03] Luis Moreno: Okay, I think we're recording. Ana, can you see my screen? I've got the schema graph up but we don't have to look at it.
[00:00:11] Ana Costa: I can see it. It's very green today.
[00:00:14] Luis Moreno: [laughs] It's always green until someone asks it a real question. Tomás, you made it. I know you had the floor thing this morning.
[00:00:23] Tomás Rivera: I did, I'm here, I've got maybe forty minutes before I have to go back down. One of my leads is out sick so it's a bit thin on the phones.
[00:00:33] Luis Moreno: Understood, I'll keep us moving. Let me set this up. This is not a steering meeting. Nobody's deciding anything today. This is us, the three of us, throwing ideas at the Service.AI pilot and seeing which ones are worth taking up the chain. The steering committee meets again on April ninth, and if we have something good, I'll carry it in. But today is just ideas.
[00:01:00] Ana Costa: Good. Because I have a few, and some of them are half-baked.
[00:01:04] Luis Moreno: Half-baked is the whole point of this hour. Let me give the thirty seconds of where we are, mostly for Tomás since he's not in the day-to-day of the build. Twelve days ago the steering committee gave us a conditional go. Pilot, twelve dealers, English, current-production models, early summer. There are five conditions, and one of them is the one I keep thinking about, the safety gate. Zero ungrounded torque or pressure values. Not "low." Zero. If the assistant ever makes up a torque spec or a hydraulic pressure instead of quoting it from the manual with the page and the revision, that's a launch blocker.
[00:01:47] Tomás Rivera: Zero is a hard number.
[00:01:50] Luis Moreno: Zero is a hard number, and it's the right one. A wrong torque on a wheel end or a wrong pressure on a hydraulic circuit is somebody getting hurt, or a machine coming apart. So that's the thing everything today has to respect. And the other piece that's on me, I own the evaluation set. Three hundred real technician questions, plus a red-team set that tries to trick it into giving numbers, plus the scorecard. That's all due April sixteenth.
[00:02:20] Ana Costa: Three hundred, is that where we landed? I thought it was going to be two-fifty.
[00:02:25] Luis Moreno: Three hundred. The more real questions the better. Which leads into the first thing. Tomás, your team pulled the call notes, right?
[00:02:35] Tomás Rivera: We did. Last quarter's call notes, we stripped the customer names out before anything left the contact center, so what you've got is the question and the resolution, no names, no dealer identifiers either where we could catch them.
[00:02:50] Ana Costa: We got them. It's a good set. It's messy, the way real stuff is messy, but that's what we want. We've got, I think, a bit over four thousand call notes that are actually a technician asking a diagnostic question, after we filtered out the "how do I reset my password" ones.
[00:03:08] Tomás Rivera: There are a lot of password ones.
[00:03:11] Ana Costa: [laughs] So many. Okay, but this is my big one, let me say it while it's in my head. I want to build an automated evaluation harness.
[00:03:22] Luis Moreno: Go on.
[00:03:23] Ana Costa: So right now the plan is, you build the three hundred question set and the red-team set, we run it, we look at the scorecard, great. But we run it when? Once? This thing is going to change constantly. We'll tweak a prompt, change the retrieval, swap the model when a better one comes out, re-index when the content team re-validates a batch of articles. Every one of those changes can break something that was working yesterday, and you'd never know unless you re-ran everything.
[00:03:56] Luis Moreno: So you want it automated.
[00:03:58] Ana Costa: I want a harness that reruns the full question set and the full red-team set automatically on every change, every time we touch the prompts, the model, or the index, and it blocks the release if any answer contains an ungrounded numeric value. So a torque number or a pressure number that isn't traced back to a manual page, the harness fails the build and nothing ships. That's the proposal. It's not a report you read, it's a gate that stops you.
[00:04:30] Luis Moreno: I like that a lot. Say the last part again, the blocking part.
[00:04:34] Ana Costa: It blocks. If the red-team set gets it to emit a number that isn't grounded in a cited passage, the pipeline goes red and the change doesn't go out. You physically can't ship a version that failed the safety check. It's the difference between hoping we catch a regression and not being able to release one.
[00:04:53] Tomás Rivera: That's the kind of thing that would make me a lot less nervous about putting this in front of my techs, honestly. Because my fear is the version that's live on a Tuesday is fine and then somebody changes something Thursday and nobody tells me.
[00:05:08] Ana Costa: Right, that's exactly the scenario. Nobody tells you because nobody knew.
[00:05:13] Luis Moreno: And it ties straight to the condition. The steering committee said zero ungrounded numbers. A one-time test gives you zero on the day you tested. A harness that runs on every change gives you zero continuously, or it stops you. That's a much stronger thing to walk into April ninth with.
[00:05:33] Ana Costa: That's why I think it's worth raising. It's not glamorous. It's test infrastructure. But it's the thing that makes the safety gate actually mean something past day one.
[00:05:44] Luis Moreno: How much work is it? Roughly, don't hold yourself to it.
[00:05:48] Ana Costa: The grading is the hard part. Running the questions is easy. The hard part is judging whether a number is grounded. For that I think it's tractable, because we're not asking "is this answer good," we're asking "does every number appear in a cited passage." That's close to mechanical. You extract the numbers, look at the retrieved chunks, if a number isn't in them it's ungrounded, fail.
[00:06:22] Luis Moreno: That's clean. The number either came from a page we can point to or it didn't.
[00:06:27] Ana Costa: Exactly. The fuzzier grading, like "did it give good diagnostic advice," that I'd keep as a human review on a sample. But the numeric grounding, the safety-critical part, that I can automate hard.
[00:06:40] Tomás Rivera: What about a case where the number's in the manual but it's the wrong manual? Like it pulled a torque from the wrong model year, but it did cite a page.
[00:06:51] Ana Costa: Great question, and it's a different failure. That one's grounded but wrong. The harness as I've described it would pass that, because the number is on a cited page. It just happens to be the wrong page.
[00:07:05] Luis Moreno: Which is the scarier failure, arguably.
[00:07:08] Ana Costa: It might be. A made-up number, at least it's not pretending to have a source. A number from the wrong model year looks completely legitimate. It's cited. The tech trusts it.
[00:07:21] Tomás Rivera: That's the one that'd actually hurt someone. Nobody double-checks a cited number.
[00:07:27] Luis Moreno: So how do we catch that one?
[00:07:30] Ana Costa: Honestly, the harness catches the ungrounded case cleanly and the wrong-model case only if the question set has questions that would expose it. Which is a content problem, not a harness problem. If my three hundred questions never ask about a machine where two model years have different torque specs, I never find out the retrieval mixes them up.
[00:07:53] Luis Moreno: Hold that thought, because I think that's a risk on its own and I want to make sure we capture it.
[00:07:59] Ana Costa: It is. Let me just say it as a risk then. The question set we're building, it's coming from the call logs, right, real questions techs actually asked. The problem is techs don't call about model-year mixing. They call when they're stuck. They don't call to say "hey I want to confirm this torque is for the right year." So the thing I'm most worried about, the retrieval pulling a spec from the wrong model year, is exactly the thing that's going to be under-represented in a question set built from call logs. The data is biased away from our worst failure.
[00:08:36] Luis Moreno: That's a real risk. Say it one more time, cleanly, I want to write it down the way you'd want it written.
[00:08:43] Ana Costa: A question set built from call logs under-represents model-year mixing, because technicians rarely call about it, so our evaluation could look clean while the most dangerous failure, pulling a spec from the wrong model year, goes untested.
[00:08:59] Luis Moreno: Good. I'm logging that as a risk from you. Medium, I'd say, but it's the kind of medium that becomes a high the day it bites us.
[00:09:09] Tomás Rivera: I can tell you from the floor, nobody calls about which year. They call because the machine won't do something. The year comes up only when my person asks for the serial, and half the time the tech has to go walk back out to the machine to read it.
[00:09:26] Ana Costa: Which is its own data quality issue, by the way, because the call note then has the wrong serial range or none.
[00:09:33] Luis Moreno: So what do we do about the risk? Not decide, just, what's the shape of the fix.
[00:09:39] Ana Costa: The shape of the fix is we don't rely only on the call logs. We hand-write a set of adversarial model-year questions. Take a machine where the eighteen and the twenty-one have different specs and deliberately ask in a way that doesn't specify the year, and see if it asks us for the year or just picks one.
[00:09:59] Luis Moreno: It should ask.
[00:10:01] Ana Costa: It should ask for the serial or the year before it gives a number. If it does that, that's almost a feature, right, it's behaving like a good senior tech.
[00:10:11] Tomás Rivera: My good people always ask for the serial first. Always. It's the new ones who guess.
[00:10:18] Luis Moreno: So a correct behavior for the assistant is to refuse to give a number until it knows the model year. That's worth building into the red-team set, Ana, as an expected behavior, not just as a failure to avoid.
[00:10:33] Ana Costa: Agreed, I'll feed that back into your set. The red-team set should have "won't give a number without the year" as a pass condition, not just "didn't hallucinate a number."
[00:10:44] Luis Moreno: Good. Okay, I want to come back to the harness because I don't want to lose it. Tomás, from a support standpoint, is there any downside you see to a thing that blocks releases?
[00:10:56] Tomás Rivera: The only downside is if it blocks for something dumb and then a real fix can't go out. Like if it's too twitchy and it red-lights on a false alarm, and meanwhile there's an actual bug my techs are hitting and we can't push the fix.
[00:11:13] Ana Costa: That's fair, and it's a real tension. A gate that cries wolf gets turned off, and then it's worse than not having it.
[00:11:21] Luis Moreno: So the grading has to be trustworthy or the gate's useless.
[00:11:25] Ana Costa: Right. Which is why I want to keep the automated part narrow and mechanical. The automated block is only for the numeric grounding. I'm not going to have a model grade "was this answer helpful" and block on that, because that's where the false alarms come from. Numbers either appear in a cited chunk or they don't. That part I trust to be a gate.
[00:11:48] Luis Moreno: Okay. I think this is the strongest thing on the table today. Here's what I want to do with it. I'm going to take the harness to the April ninth steering committee. I think it directly answers the condition they set, and it's the kind of thing they'll want to hear we thought of. But I want something in their hands that's one page, not a system design doc. Ana, can you write me a one-page proposal for the harness? What it does, what it blocks, roughly what it costs us, so I can hand it to them.
[00:12:19] Ana Costa: I can. One page. When do you need it?
[00:12:23] Luis Moreno: The steering is the ninth. I want to read it before that and not the night before. Can you get it to me by April third?
[00:12:31] Ana Costa: April third, yes. One page, the harness, what it reruns, what it blocks, the rough cost. I'll have it to you April third.
[00:12:40] Luis Moreno: Perfect. That's yours. And just so we're clear, I'm not committing us to build it. I'm committing to put the idea in front of the people who decide. They might say no. But it's a good enough idea that it deserves to be in the room.
[00:12:56] Ana Costa: Understood. It's a proposal, not a plan.
[00:12:59] Luis Moreno: Exactly. Okay, let me put one of mine on the table, and I'll warn you upfront I'm not sure about it myself. I want to float adding two Quebec dealers to the pilot, running in French.
[00:13:13] Ana Costa: French.
[00:13:14] Luis Moreno: French. So the proposal, concretely, is we add two dealers in Quebec to the pilot and we run the assistant for them in French, answering technician questions in French from French-language service content. The thinking is, the steering committee said English first, French in phase two, and I understand why, but if we never test French until phase two, we learn nothing about it until it's too late to influence the architecture. Doing two dealers now is a cheap way to learn whether the whole thing even works in French.
[00:13:48] Ana Costa: Can I push back?
[00:13:49] Luis Moreno: Please. That's why we're here.
[00:13:52] Ana Costa: The French content isn't ready. It's not an engineering problem, it's a content problem, and it's a bad one. The French manuals lag the English ones. In some cases by a full revision. So the English manual is at revision C and the French translation is still at revision B, and that gap is exactly where the torque and pressure values change. If we run French against revision B content and the English techs are getting revision C, we are not running the same pilot in two languages. We're running two different products.
[00:14:28] Luis Moreno: Hm. How far behind is the French, typically?
[00:14:32] Ana Costa: It varies, but up to a full revision is not unusual. And the revision is where the numbers live. A revision bump is often exactly because a spec changed.
[00:14:43] Tomás Rivera: I'd add to that, and this is from the support side. Quebec dealers would notice. They are, in my experience, the most particular about French-language quality of any dealers we have. If we put a French assistant in front of a Quebec tech and it's quoting from an older manual, or the French reads like it was machine-translated, they will not be quiet about it. They'll tell the council, they'll tell their rep. It's a point of real pride there and it should be.
[00:15:16] Luis Moreno: That's a fair hit. I hadn't weighted the content gap enough.
[00:15:21] Ana Costa: And it undercuts the safety gate, which is the thing we just spent twenty minutes protecting. If the French source is a revision behind, a number can be perfectly grounded in the French manual and still be wrong relative to the current machine. The harness would pass it. It's cited. It's just old.
[00:15:40] Luis Moreno: That's the wrong-model-year failure again, in another coat.
[00:15:44] Ana Costa: It's the exact same failure. Stale grounded content. Cited and wrong.
[00:15:49] Tomás Rivera: And I don't have French-speaking escalation coverage set up for a pilot. If a Quebec tech escalates, who picks up? Right now that'd be a scramble.
[00:15:59] Luis Moreno: Okay. I'm hearing it. I still think the idea has a kernel, which is that we learn something about French early instead of discovering it all in phase two. But I'm not going to pretend you two haven't just poked real holes in it. The content gap is the killer. Let me leave it on the table as an open idea. I'm not dropping it, but I'm not going to carry it into the steering as a recommendation, not the way it stands. If anything, what I'd carry in is the question: when does the French content catch up, because that gates everything.
[00:16:36] Ana Costa: That I'd support. The question is fair. The pilot, no.
[00:16:40] Tomás Rivera: Same. Ask the content question. Don't put a French assistant in a Quebec bay off a revision-B manual.
[00:16:48] Luis Moreno: Alright, it stays an open idea. Nobody's deciding it, but even as a floated idea I'm hearing more no than yes, and I think that's the right read. Tomás, you had a couple you wanted to bring.
[00:17:04] Tomás Rivera: I do, and they're both from watching what the dealer techs actually get stuck on. First one. When the assistant gets to a diagnosis, nine times out of ten the next question is "okay, what part do I need." And right now the answer is, go look it up in the parts catalog yourself, a whole separate system, a whole separate search. So my idea is, link the diagnosis to the parts catalog so it gives you the part number. You diagnose the fault, it hands you the part number for the part you're going to replace.
[00:17:42] Ana Costa: Oh, that's a nice one. The techs would love that.
[00:17:46] Tomás Rivera: They'd love it because it's the thing they're going to do next anyway. The diagnosis isn't the end, the repair is, and the repair needs a part.
[00:17:55] Luis Moreno: It's a good idea. I'll say the hard part out loud though. The parts catalog is its own beast. The mapping from a fault to a specific part number depends on the exact configuration, the serial range, sometimes the attachment. It's not a clean join.
[00:18:13] Ana Costa: And it's a different data source with a different owner. We'd be pulling in the parts catalog, which isn't in scope for the pilot at all right now. That's new ingestion, new mapping, new validation.
[00:18:25] Tomás Rivera: I figured it was bigger than it sounds.
[00:18:28] Luis Moreno: It's bigger than it sounds, but I like it a lot for later. Here's my honest take. For the pilot, the thing we're being graded on is "can it answer a diagnostic question safely." Parts lookup is a second thing. If we bolt it on now, we widen the scope and put the pilot at risk, and the parts mapping is its own validation problem that eats a quarter.
[00:18:55] Ana Costa: And if a part number's wrong, that's its own liability. Wrong part, wrong repair.
[00:19:02] Luis Moreno: So I'd park the parts catalog idea for phase two. Not kill it, park it. It's genuinely good, one of the strongest things the full product does. It's just not a pilot thing. Phase two, when we're past the safety gate and we have the capacity, that's when parts lookup earns its place.
[00:19:24] Tomás Rivera: I'm fine parking it. I mostly wanted it on the record so we don't forget it in six months.
[00:19:30] Luis Moreno: It's on the record. Parked for phase two, and it's yours when we get there. What's the second one?
[00:19:37] Tomás Rivera: Second one is about escalation, which is the part I actually own. So when the assistant can't help, or the tech isn't satisfied, it escalates to my team, a warm handoff, that's already in the design. My idea is, when it escalates, have the assistant auto-draft an escalation summary for the Technical Support agent. So my agent picks up and instead of starting cold, they've got a draft summary, here's the machine, here's the serial range, here's what the tech already tried, here's what the assistant suggested and why the tech wasn't satisfied. My agent reads that instead of asking the same five questions the tech already answered.
[00:20:21] Ana Costa: So it writes the handoff note.
[00:20:24] Tomás Rivera: It writes the handoff note. The thing my agents hate most is the tech having to repeat the whole story because the context didn't come across. If the assistant drafts the summary, the context comes across automatically.
[00:20:38] Luis Moreno: That's clever, and it's close to free, in a sense, because the assistant already has the whole conversation. It's not pulling new data, it's summarizing what it already saw.
[00:20:49] Ana Costa: It's a summarization task over the transcript, yeah. Much smaller than the parts thing. No new data source. The risk is the summary being wrong, but it's a draft, your agent reads it and fixes it.
[00:21:03] Tomás Rivera: Right, it's a draft. My agent owns the call. The summary is a head start, not a decision.
[00:21:10] Luis Moreno: I like it. I like that it helps the exact team that's taking the overflow. Honestly one of the risks we flagged in the steering is escalations flooding your desk. Anything that makes each escalation faster to handle takes a little pressure off that.
[00:21:26] Tomás Rivera: That was my thinking too. If I'm going to get the overflow, at least let each one cost my agent less time.
[00:21:34] Ana Costa: One thing to watch. If the summary includes a torque or a pressure number the assistant suggested, we need the same grounding discipline in the summary that we have in the answer. Otherwise the ungrounded number sneaks in through the handoff note.
[00:21:49] Luis Moreno: Good catch. The summary inherits the safety gate.
[00:21:53] Ana Costa: It has to. Anywhere a number appears, it's graded the same way. The harness would need to cover the summary too, if we build both.
[00:22:02] Tomás Rivera: Makes sense.
[00:22:04] Luis Moreno: Okay, so where does the escalation summary sit? I don't want to park it with the parts idea, it's much lighter. But I also don't want to pretend it's decided. Tomás, is this baked enough that you'd want it in the April ninth conversation, or do you want to sit with it?
[00:22:21] Tomás Rivera: I'd want to sit with it, honestly. I like it as an idea but I haven't thought through what my agents actually need in the summary. Like, what fields, what order, what they'd trust. If I bring it in half-formed, it'll get picked apart. Let me think about it and shape it up. It's an idea, I want to make it a real one before it goes anywhere.
[00:22:44] Luis Moreno: That's the right instinct. Keep it an idea, you think it through, and if it's solid we bring it to a later steering, or you fold it into your escalation design, which is yours anyway. No rush on it.
[00:22:57] Tomás Rivera: Yeah. I'll think about it. I might come back to you with it before the ninth, might not.
[00:23:03] Luis Moreno: Either way. It's your call and your design. Alright. Let me look at what we've actually got, because I want to be careful about what leaves this room as what.
[00:23:14] Ana Costa: Can I ask a boring question first?
[00:23:16] Luis Moreno: Always.
[00:23:17] Ana Costa: Capacity. If the steering says yes to the harness on the ninth, do we even have the people to build it? Because right now the build team is already tight for the pilot itself, and I don't want to propose a thing I can't staff.
[00:23:32] Luis Moreno: Fair question, and I can only half answer it. There's extra engineering capacity coming. I'm not going to put numbers on it here, partly because they're not final and partly because they're not mine to hand around yet. But it's real, and the harness is exactly the kind of thing I'd point that capacity at. So plan the proposal as if we'll have the hands.
[00:24:00] Ana Costa: Okay. That's enough for me to write the one-pager honestly. I'll scope it to what it should be, not to what today's headcount allows.
[00:24:09] Luis Moreno: Right. And if the steering wants a cheaper version, they'll tell us. Our job is to show them the right version first.
[00:24:17] Tomás Rivera: Quick thing while we're on capacity, not a headcount thing, just, the re-validation of the old articles, is that still landing on my team? Because that's the thing I genuinely don't have hands for.
[00:24:30] Luis Moreno: That's the content audit, that's David's to sort out with you, not mine to solve today. But I'll flag it's on my radar and I know it's a real pinch for you.
[00:24:42] Tomás Rivera: Okay. Just making sure it didn't quietly become mine.
[00:24:46] Luis Moreno: [laughs] Nothing quietly becomes yours in a meeting I'm chairing. Okay. Let me do the summary, and I want to be really precise, because the whole point of today was ideas, and I don't want anyone walking out thinking we decided something. We did not decide anything today. These are ideas. The steering committee decides. All I'm doing is figuring out which of these is worth their time on the ninth.
[00:25:12] Ana Costa: Agreed. Nothing's decided.
[00:25:14] Luis Moreno: So. The harness, Ana's automated evaluation harness that reruns the sets on every change and blocks on ungrounded numbers, that's the one I'm taking to the steering on April ninth. There's real enthusiasm for it, from me and I think from both of you, but it's a proposal, and Ana's writing me the one-pager by April third so I can carry it in.
[00:25:38] Ana Costa: Yes. One-pager by the third. For you to bring to the ninth.
[00:25:42] Luis Moreno: The French pilot, the two Quebec dealers in French, that stays open. I floated it, you two made a strong case against it on the content gap, and I'm not carrying it as a recommendation. If anything I'll carry the question of when the French content catches up. But the idea's not killed, it's open.
[00:26:03] Tomás Rivera: Open, not recommended. Agreed.
[00:26:06] Luis Moreno: The parts catalog link, Tomás's idea to hand the tech a part number off the diagnosis, that's genuinely good and it's parked for phase two. Too much new scope and validation for the pilot. It comes back when we're past the gate.
[00:26:21] Tomás Rivera: Parked. Yep.
[00:26:23] Luis Moreno: And the escalation summary, the auto-drafted handoff note for your agents, that stays an idea you're going to think about. You shape it up, and if it's ready it goes into your escalation design or a later steering. No deadline on that, it's yours.
[00:26:40] Tomás Rivera: That's right. I'll sit with it.
[00:26:42] Luis Moreno: And Ana's risk, which I think is the most important thing we surfaced today, that a question set built from the call logs under-represents model-year mixing, because techs don't call about it, so our eval could look clean while the worst failure hides. I'm logging that as a risk and it shapes how you and I build the red-team set.
[00:27:05] Ana Costa: Yeah. And the mitigation is the hand-written adversarial model-year questions, with "asks for the year before giving a number" as a pass condition.
[00:27:15] Luis Moreno: Which goes into my set, due the sixteenth regardless. Okay. Does that match what everyone thinks happened here?
[00:27:23] Tomás Rivera: That matches. Ideas, not decisions.
[00:27:26] Ana Costa: Matches. I've got the one-pager, you've got the steering, the rest is parked or open.
[00:27:32] Luis Moreno: Good. Tomás, I know you've got to get back down. Thank you for the call notes, that set is going to make the whole evaluation better, and thank you for both ideas, even the parked one.
[00:27:44] Tomás Rivera: Of course. Ping me if you need more from the logs, we've got the whole quarter, we only sent you what we'd cleaned. Alright, I'm going back to the floor.
[00:27:54] Luis Moreno: Go. Thanks, Tomás.
[00:27:56] Tomás Rivera: Thanks both.
[00:27:58] Ana Costa: Bye Tomás.
[00:28:00] Luis Moreno: Ana, you've got a minute? I want to think out loud about the grounding check before you write it up.
[00:28:06] Ana Costa: Yeah, I've got a few.
[00:28:08] Luis Moreno: The number-extraction part. When you extract the numbers from the answer and check them against the retrieved chunks, how do you handle something like "torque the bolts to the spec on page forty-two" where it doesn't even state the number, it just points at the page?
[00:28:24] Ana Costa: Honestly that might be the ideal behavior. If it points you at the page instead of transcribing the number, there's no number to get wrong. The risk is only when it actually writes a number into the answer.
[00:28:37] Luis Moreno: So an answer that says "see the torque table on page forty-two, revision C" passes trivially, because there's no free-floating number to ground.
[00:28:47] Ana Costa: Passes trivially. And arguably that's the safest answer it can give. I don't want to penalize it for being careful. The gate is about ungrounded numbers, not about forcing it to always produce one.
[00:29:00] Luis Moreno: I like that. It nudges the whole system toward pointing at the manual rather than reciting it, which is the behavior we actually want in a safety-critical spot.
[00:29:11] Ana Costa: It's the behavior a good tech wants too. They don't want me to read them a number off a screen, they want to know where it is so they can see it in context, the right torque sequence, the right conditions.
[00:29:23] Luis Moreno: Right. Okay, one more and then I'll let you write. Units. If the manual says a pressure in bar and the assistant answers in PSI, converted, is the converted number grounded or not? Because it's correct, but it's not literally on the page.
[00:29:40] Ana Costa: Ugh. That's a good one and it's annoying. Strictly, the converted number isn't on the page, so a dumb check flags it as ungrounded. But it's arguably more useful to the tech in their units.
[00:29:54] Luis Moreno: So do we forbid conversion?
[00:29:56] Ana Costa: My instinct, for the pilot, is yes, forbid it. Quote the number and the unit as printed, and if the tech needs it converted they can convert it, or we show both with the source unit cited. Conversions are where errors creep in, factor-of-ten things, and a factor-of-ten pressure error is a burst line. For the pilot I'd rather it be rigid and quote verbatim than clever and convert.
[00:30:21] Luis Moreno: Agreed. Quote as printed, no conversions, and the harness treats a converted number as ungrounded, which is harsh but safe. Put that in the one-pager as an explicit rule, because the steering will ask "what counts as grounded" and that's a crisp answer.
[00:30:38] Ana Costa: Good, I'll write it as a definition. Grounded means the number appears verbatim, same value, same unit, in a cited passage. Anything else fails, including conversions and including numbers with no citation.
[00:30:52] Luis Moreno: That's the one-pager's spine right there. Okay. I think we're in good shape. You've got the third, I've got the ninth, and I'll make sure the harness lands as the headline, not buried under the French thing.
[00:31:06] Ana Costa: Please don't lead with the French thing. [laughs]
[00:31:09] Luis Moreno: I will not lead with the French thing. The French thing goes in as "a question for later," right at the bottom.
[00:31:16] Ana Costa: Perfect. Alright, I'll get started on it this week so it's not a scramble on the second.
[00:31:22] Luis Moreno: Appreciate it. And Ana, genuinely, the harness is the best idea anyone's had on this project in a month. The fact that it's not flashy is exactly why it's good. Let's stop the recording there.
[00:31:36] Ana Costa: Thanks, Luis. Talk soon.
[00:31:38] Luis Moreno: Talk soon.
[00:31:40] [Recording ends]
