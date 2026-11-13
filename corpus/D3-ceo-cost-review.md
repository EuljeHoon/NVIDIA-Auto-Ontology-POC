---
doc_id: D3
title: CEO review: Service.AI cost
doc_type: transcript
date: 2026-03-10
classification: vp
meeting_id: M3
teams_channel: Executive staff
project: Service.AI
attendees: Karen Holt; Marcus Webb; Elena Park
---

[00:00:05] Karen Holt: Alright, let's get going, I've got a hard stop at the half hour. Elena, this is your meeting. You asked to bring the Service.AI thing up to me and Marcus, so the floor is yours.
[00:00:19] Elena Park: Thanks, Karen. Yes, so this is the review I promised you I'd bring to you. Service.AI is an assistant for our dealer service technicians. A tech is standing next to a machine, it's throwing a fault, and today they dig through the service manual or call our support line. This answers their repair questions from the manuals, with citations back to the source.
[00:00:44] Karen Holt: I've heard the shape of it. I want the money today, not the demo.
[00:00:49] Elena Park: Understood, that's exactly why I'm here. I brought the one-page business case Luis wrote up. It's in front of both of you.
[00:00:58] Marcus Webb: I've got it. One page, I appreciate that for once.
[00:01:03] Elena Park: [laughs] I told him one page or I wouldn't take it. So the headline is, we think we can build this in-house, on our own AWS account, for a year-one cost of about one point two million. That's the pilot plus the build.
[00:01:21] Elena Park: Before the alternative, let me give you why it's worth one point two, because that's what my team brought me last month. I'm sponsoring this, it's my program now. Two gains. A diagnosis that takes a tech about three point four hours today gets down to about two point seven, so roughly twenty percent faster. And repeat repairs cost us about fourteen million a year in warranty; the team's conservative number is about two million a year saved.
[00:01:51] Karen Holt: Twenty percent faster and two million a year. Those are the two numbers I should remember?
[00:01:58] Elena Park: Those two. Everything else supports them. It would also take load off Technical Support, about eighteen thousand calls a month today, but I'm not leading with that.
[00:02:09] Karen Holt: And how big is the pilot? I'm not funding the whole dealer network on a slide.
[00:02:15] Elena Park: Ten dealers. That's what the team proposed and it's what I'm asking for. Small enough to support hands-on, big enough to learn something. And it's built on AWS Bedrock, in our own account.
[00:02:29] Marcus Webb: Ten dealers. Good, that keeps the usage bill small while we learn.
[00:02:35] Elena Park: One more thing you should hear from me now, not later. David Okafor flagged that support calls probably go up during the pilot before they go down. Techs try it, it isn't good yet, and they call anyway. He called it a medium risk, and we're planning for the hump.
[00:02:53] Karen Holt: Fine. I'd rather know now, and I'll expect the calls to go up before they come down. And the alternative is buying something off the shelf.
[00:03:06] Elena Park: Right. There's a vendor product that does roughly this. If we bought it and ran it at full scale across the dealer network, it's about four million dollars a year, every year, as a subscription.
[00:03:20] Marcus Webb: Four million a year, ongoing. And that's before we've customized it to our manuals.
[00:03:27] Elena Park: Correct. And it's their platform, their model, their roadmap. Our service data and our manuals sit in their tenant, on their terms. The build option, the knowledge stays in our own account, the run cost is ours to control, and we're not locked into one vendor's pricing forever.
[00:03:42] Karen Holt: Marcus, give me the finance read. Is building actually cheaper or does that four million turn into six once we staff it ourselves?
[00:03:52] Marcus Webb: So the honest version. Year one, building is clearly cheaper than buying, no contest, because we're piloting, not running at full scale. A subscription you pay the same four million whether ten technicians use it or ten thousand. Building, we pay for what we actually use, which in a pilot is small. The risk with building isn't the pilot, it's the run cost later. Model usage is priced per conversation, and if adoption takes off, that bill grows right along with it. That's the number I don't fully trust yet, because we've never run anything like this at that volume.
[00:04:18] Karen Holt: So your worry is the usage cost, not the build.
[00:04:23] Marcus Webb: Exactly. I want to flag that as a real risk. Model usage cost could grow faster than we've planned for. I'd call that a medium risk at this stage, not a reason to stop, but something we watch.
[00:04:38] Karen Holt: Noted, let's keep that on the list. Model usage growing faster than planned, medium. Elena, if I give you money, how much are you actually asking for?
[00:04:51] Elena Park: Luis's estimate is one point two for year one. I'd like a little headroom over that for the unknowns Marcus just named.
[00:05:01] Marcus Webb: How much headroom.
[00:05:04] Elena Park: I'd be comfortable if the ceiling were one and a half.
[00:05:09] Marcus Webb: A million and a half as a hard cap. Not a target, a cap. You come back to me before you spend a dollar over it.
[00:05:18] Elena Park: Agreed, as a cap.
[00:05:21] Karen Holt: Okay. Let me say this one plainly so we all heard the same thing. I'm approving a Service.AI pilot of ten dealers with a year-one budget cap of one and a half million dollars. That's the decision. Elena, you own staying under it.
[00:05:38] Elena Park: Understood. One point five million cap, year one.
[00:05:43] Karen Holt: And on build versus buy. Marcus, you're satisfied building is the right call?
[00:05:49] Marcus Webb: For the pilot, yes. Paying four million a year to a vendor to pilot something we can build for a fraction of that makes no sense. If the pilot proves out and we go to full scale, we revisit, but we don't start by writing a four-million-dollar annual check.
[00:06:08] Karen Holt: Then here's the second decision, said plainly. We are not buying the vendor product. We build it in-house. The vendor's roughly four million a year at full scale is not a path we're taking.
[00:06:22] Elena Park: Good. That's what the team wanted to hear.
[00:06:26] Karen Holt: Don't celebrate yet. I'm not handing out a million and a half and walking away, that's not how I work. Marcus, this is the part I care about most.
[00:06:35] Marcus Webb: The checkpoint.
[00:06:37] Karen Holt: The checkpoint. I want a hard look at whether this is working before anyone talks to me about rolling it out wider.
[00:06:46] Marcus Webb: I'd tie it to launch, not to today's date. Launch is still weeks out. Ninety days after the pilot goes live, we look at the numbers.
[00:06:57] Karen Holt: That works. So decision three. There's an ROI checkpoint ninety days after launch, and we do not approve any wider rollout before that checkpoint.
[00:07:09] Elena Park: Ninety days after launch, before any wider rollout. Clear.
[00:07:14] Marcus Webb: And I'll want real numbers at that checkpoint. Time saved, warranty impact, and the actual usage bill against the cap. Not a slide of anecdotes.
[00:07:26] Elena Park: You'll get the actuals. That's fair.
[00:07:30] Karen Holt: Good. Elena, before you got here, the ask was for you to take this to me. You've done that, this meeting is that. And you were going to bring me Luis's business case, which you did, it's in my hand. So both of those are closed as far as I'm concerned.
[00:07:50] Elena Park: Yes. Taking it to you and bringing the business case, both done. This was the step.
[00:07:57] Karen Holt: So what happens next. Who does what.
[00:08:01] Marcus Webb: I'll set up the budget line so the team can actually draw against it. Give me until the twentieth.
[00:08:08] Karen Holt: March twentieth, you own the budget line.
[00:08:12] Marcus Webb: March twentieth, that's mine.
[00:08:15] Elena Park: And I'll carry the approval back down to Luis so the team can start. I'll have told him it's approved by the seventeenth.
[00:08:24] Karen Holt: By March seventeenth, Elena tells Luis the pilot's approved. Good.
[00:08:29] Elena Park: Yes. By the seventeenth.
[00:08:32] Karen Holt: Let me recap so the record's clean. One, I'm approving the ten-dealer pilot with a one-point-five-million-dollar year-one cap. Two, we build in-house, we're not buying the four-million-a-year vendor product. Three, there's an ROI checkpoint ninety days after launch before any wider rollout.
[00:08:54] Elena Park: That's all three.
[00:08:56] Karen Holt: And the actions. Marcus sets up the budget line by March twentieth. Elena tells Luis the pilot's approved by March seventeenth. And we're carrying one risk, the model usage cost possibly growing faster than planned, medium, that Marcus raised.
[00:09:15] Marcus Webb: That's a complete list.
[00:09:17] Karen Holt: Elena, anything you need from me that you're not getting?
[00:09:21] Elena Park: No. The cap gives me room, the build decision unblocks the team, and the checkpoint is fair. This is everything I came for.
[00:09:31] Karen Holt: Then don't make me regret the number. One and a half is the ceiling, the usage bill is the thing I expect to hear about first if it goes sideways.
[00:09:42] Marcus Webb: I'll be watching that line more closely than she will.
[00:09:46] Elena Park: [laughs] I have no doubt.
[00:09:49] Karen Holt: Good. Marcus, anything else from finance before I let you both go?
[00:09:54] Marcus Webb: Only that I want the checkpoint on my calendar the day the pilot launches, so ninety days isn't something we discover after the fact.
[00:10:03] Karen Holt: Agreed. Elena, you'll give Marcus the launch date the moment it's set.
[00:10:09] Elena Park: I will. The moment Luis locks it, Marcus gets it.
[00:10:14] Karen Holt: Then we're done early, which never happens. Thank you both. Elena, nice work keeping it to the money.
[00:10:22] Elena Park: Thank you, Karen. I'll get the word to Luis this week.
[00:10:26] Karen Holt: Do that. We're adjourned.
[00:10:29] [Recording ends]
