# SourceTrack: presentation script

About 8 minutes for the slides, then the live demo. Open `slides.html` in a browser, press **F** for full screen, and use the arrow keys or click to move on.

Fill in `[Team member names]` on slide 1 before the day. All study numbers come from our three fictional sample sources in `samples/`. The other numbers come from our live test on 17 December 2026.

---

## Slide 1: SourceTrack (0:00 to 0:30)

Good morning everyone. We’re Team 2, and this is SourceTrack.

In one sentence, SourceTrack turns a pile of research documents into answers you can check, line by line.

In the next eight minutes we’ll cover the problem it solves, how it keeps every answer honest, and the research tools we built on top. Then we’ll show you the whole app working live.

> Note: Introduce each team member by name here.

## Slide 2: The problem (0:30 to 1:20)

Research teams lose hours searching long documents and copying out evidence by hand. When you ask a normal AI tool to summarise, it blends everything into one smooth answer.

To test SourceTrack, we wrote three sample sources about nurses and night shifts.

- The first, a field study of 120 nurses, says nurses made **18 percent** more medication errors at night.
- The second, a survey of **4,000** nurses, says that gap shrinks to just **2 percent** once you take staffing into account.
- The third, a policy brief, says **61 percent** of incidents happened on understaffed wards.

A blended summary hides that disagreement, and it never tells you where a number came from. That’s what we set out to fix.

> Note: Point at each number as you say it.

## Slide 3: How it works (1:20 to 2:00)

Using SourceTrack takes three steps.

First, **upload**. You can add PDF, Word, text or Markdown files of up to 10 megabytes. We split each one into passages and remember exactly where each passage sits in the document.

Second, **ask** a question in plain English. DeepSeek answers using only your own sources.

Third, **verify**. Every sentence has a small numbered marker that takes you to the words it came from.

In our live test, every AI feature answered in about two to four seconds.

## Slide 4: Our core rule (2:00 to 2:40)

This is the rule everything else rests on. Every quote is checked word for word against the source before you see it.

The AI has to copy its evidence exactly. Our own code, not the AI, then looks for that text in the passage. If the text isn’t there, the claim is dropped and never reaches the screen.

When we tested 11 AI features live, **zero** quotes failed that check.

> Note: Pause after “zero”.

## Slide 5: Facts vs. opinions (2:40 to 3:20)

Next, we keep facts and opinions strictly apart.

A **fact**, shown in green, always carries a citation. Our code labels it as a direct quote, a paraphrase, or a synthesis of several sources.

An **opinion**, shown in amber, is the AI’s own judgement. It never carries a citation, and it shows a confidence level.

That way a reader always knows what the sources actually say and what is just the AI’s interpretation.

## Slide 6: Quote in context (3:20 to 3:50)

Clicking any citation opens an inspector with the exact sentence, highlighted inside its paragraph.

In this example, the 2019 authors admit that they “cannot fully separate the effect of the shift from the effect of staffing.” That one sentence changes how much you should trust their 18 percent.

Checking a source takes seconds, not minutes.

## Slide 7: Consensus matrix (3:50 to 4:30)

When you compare sources, SourceTrack doesn’t average them. It sorts what it finds into a matrix.

Across our three sources it found **3** agreements, **3** contradictions, **4** differences in method, and **2** changes over time.

For example, the 2019 study calls night shifts a major risk, but the 2024 survey finds no significant link once staffing is adjusted for. Every entry links back to its quotes.

## Slide 8: Audit and evidence graph (4:30 to 5:15)

Two tools show how strong the evidence really is.

The **bias audit** checks one source on five points. The 2024 survey passed on sample and recency, raised concerns on scope, assumptions and framing, and came out with **medium** reliability overall.

The **evidence graph** maps each conclusion to the sources that back it. For “should hospitals limit night shifts?”, it found **5** conclusions. **4** were contested and **1** was weak, and **2** were bottlenecks that rest on a single source.

Our code works out those strength ratings from the citations. The AI doesn’t guess them.

## Slide 9: Learning tools (5:15 to 6:00)

We also built two tools that test your own thinking.

**Lecturer review** marks a draft the way a lecturer would. We gave it a draft that said night shifts “clearly cause” more errors. It rated the draft **weak** and gave **4** critiques: an overclaim, a missing counterargument, an unsupported leap and weak evidence. Each critique cites the source that proves the point.

The **viva simulator** acts as an examiner. It asks a question, scores your answer from 0 to 5, and then asks a follow-up.

## Slide 10: From reading to action (6:00 to 6:40)

Reading has to turn into work.

The **sprint task digest** pulled **6** tasks from our three sources: 2 to verify, 2 open questions, 1 to read and 1 to write. Each task links to the quote that created it.

A **living brief** updates as sources arrive. We wrote a brief from one source, then refreshed it with all three, and SourceTrack showed exactly what was added, removed or changed between version 1 and version 2.

## Slide 11: How it’s built (6:40 to 7:30)

Under the hood, SourceTrack uses a Vue front end, a FastAPI back end, a PostgreSQL database, and DeepSeek for the AI.

We have **91** automated tests, and all of them pass.

We also worked hard to keep running costs low. After tuning, the AI uses **37 percent** fewer output tokens, and about **80 percent** of input tokens on repeat calls come from DeepSeek’s cache, which costs less.

The whole app starts with one command: `python3 main.py`.

## Slide 12: Live demo (7:30 to 8:00)

Next, we’d like to add support for scanned PDFs, shared team libraries and exporting briefs to Word.

But the best way to show SourceTrack is to use it, so let’s see it working.

> Note: Close the slides now and start the demo. Questions come at the end.

---

## Demo checklist (after the slides)

1. Before the talk, run `python3 main.py` and sign in with the demo account (`demo@sourcetrack.app` / `demo-password-2026`).
2. **Library:** show the 3 sources and open one summary.
3. **Ask:** type “Do night shifts raise medication error rates among nurses?”, click a citation marker, and show the highlighted quote.
4. **Compare:** show the contradictions column.
5. **Review:** paste the “clearly cause” draft and show the weak verdict.
6. **Tasks** or **Briefs**, if there is time.
