# Poster talk: sections 4–9 (about 4 minutes)

Source: `macdmi_poster_final.pdf`. About 540 words, about 4 minutes at a relaxed pace. Times are cues, not limits.

## 4 · Setup (0:00–0:35)

To test this, we built our own benchmark: 30 tasks across Pages, Numbers and Keynote. Existing Mac benchmarks mostly ask for one change. Eighteen of ours need three or four changes across at least two surfaces (menus, inspectors, dialogs), because that's where navigation actually costs something.

We compare four interfaces. **S1** is a normal GUI agent: a screenshot plus the control list. **S2** adds the navigation map as text. **S3** is full DMI: the map plus tools to declare targets. **S4** is ours: instead of the whole map, the agent retrieves only the slice it needs. Two models, two repeats each: 480 runs.

## 5 · Solution (0:35–1:00)

It works in two halves. *Offline*, once per app, we crawl every menu and panel through macOS Accessibility and build a navigation map. That takes 35 to 74 minutes per app. *Online*, the agent no longer clicks Format, then Font, then Bold. It just declares "go to Bold", and deterministic code walks the map and does the clicking.

## 6 · Evaluation (1:00–2:00)

Both models solve almost every task (Terra 240 of 240), so the question is efficiency.

On multi-surface tasks, DMI cuts Terra's LLM calls by **42%**. The original paper reports 43.5% on Windows Office, so **the idea ports**. If you count only the navigation steps, it's 7.2 down to 2.9, a 59% cut. Cost per solved task drops 28%.

Two findings matter most:

- **Depth decides.** On single-surface tasks the gain nearly disappears: only 9%. DMI pays off when there are menus and dialogs to get through.
- **Retrieval suffices.** The full map makes every prompt about 31K tokens. Our retrieved slice brings that down to 11K and keeps most of the gain: 50% against 59%. For the smaller model it works better than the full map.

## 7 · Stability and failures (2:00–2:45)

Is the map stable? Control IDs survive a relaunch and a window resize 100%. But if we replay stored routes from a fresh start, only 60 to 75% work. The crawler credits a click with whatever appears after it, even when that was a side effect of an earlier click. So: **right control, wrong route.**

One gap with the paper: only 17% of our DMI runs finish in a single step, against over 61% on Office. Our `visit` *presses* controls; it doesn't *set state*. The agent can't say "Bold on" or "opacity 50%", so it navigates with DMI and then still clicks. Our tasks also bundle several changes each.

## 8 · Next steps (2:45–3:00)

That leads to our main next step: **declare states**, set and checked in one call. Then extend to the Apple apps in macOSWorld and MacAgentBench, and run existing agents there with and without DMI.

## 9 · Reflection (3:00–4:00)

Two thoughts I find most interesting.

First, **the bottleneck is the harness, not the model.** Agents like OpenClaw already run Macs through skills. Package DMI as a skill (the map plus `visit`) and they declare instead of click. No new model needed.

Second, **agents now get their own computers.** OpenAI Dots, Meta Muse and Claude Duet each run on a dedicated machine. If the machine belongs to the agent, why is it still driving a GUI built for humans? Even with DMI, 44% of our agents' actions were still GUI clicks or typing. So either we drop the GUI for agents, or we build something like DMI into the OS. Either way, the OS interface for agents needs rethinking.

**Takeaway:** DMI works on macOS, and its gain grows with navigation depth.

---

## If asked

- **42% vs 59%?** 42% counts all LLM calls (10.2 → 5.9). 59% leaves out the 3 fixed calls every run makes (7.2 → 2.9). Same saving, different denominator.
- **444/466?** Targets inside `visit` commands in the 144 multi-surface S3/S4 runs, not runs. The misses: 13 malformed commands, 8 not found, 1 timeout.
- **7 failures?** All Luna. Four without DMI: three wrong judgments ("bold already on") and one step-cap hit. Three with DMI: Keynote kept opacity at 100% after the typed 50% (twice), and one empty text selection.
- **Why not 61% one-step?** `visit` sets text but not toggles or pop-ups, and our tasks need 3–4 changes each; the 61% comes from mostly single-change Office tasks.
