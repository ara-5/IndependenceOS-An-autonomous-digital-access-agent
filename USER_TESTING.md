# User testing kit

A 20-minute remote session with a blind or low-vision participant who already uses a screen reader. The aim is to learn whether IndependenceOS helps, where it fails, and whether people trust it. It is **not** to prove it works, so write down failures as carefully as successes.

## Before you start

- [ ] Two to five participants is enough for a first round. Say in any write-up that it was a small, early test.
- [ ] Decide how you will find them: an association for the blind, a university accessibility or disability-services office, an assistive-technology trainer, or a personal contact. Ask the organization to forward the message below; do not approach strangers directly.
- [ ] Offer something in return (a gift card or a donation in their name), and say so in the invitation.
- [ ] Use the **fictional profile only** (Amira Hassan). Never ask participants for their real ID, phone or email.
- [ ] Run it on a quiet, stable computer, and test the whole session once yourself first.
- [ ] Get written or recorded verbal consent before recording anything.

## Invitation message (edit the bracketed parts)

> **Subject: Help us test a tool for people who find some websites hard to use**
>
> Hello, I'm [name], a [student/developer] in [city]. I'm building IndependenceOS, a tool that completes online forms on a person's behalf while asking permission before anything important. It is meant for people who use screen readers, and I would like to learn from people who do.
>
> I'm looking for [2-5] volunteers for one 20-minute video call. You would try one made-up form task with and without the tool, using your own screen reader. Nothing real is submitted and no personal information of yours is needed. The test is of the tool, not of you: if something is confusing, that is my mistake, and it is exactly what I need to hear.
>
> You can stop at any time. With your permission I will record the call to take notes; the recording is deleted after [30 days] and not shared. As thanks, I can offer [gift card / donation].
>
> If you are interested, reply with a time that suits you, and tell me which screen reader you use. Thank you, [name, contact]

## Consent (read aloud at the start)

"Thank you for helping. I will ask you to try a made-up website form, once the way you normally would and once with my tool. We are testing the tool, not you. You can stop at any time, skip any task, or ask me to stop recording, with no explanation needed. I would like to record the call so I can take accurate notes; it will be deleted after [30 days] and not shared with anyone outside this project. We will use a fictional person's details, so you do not need to share anything private. Is it okay to continue, and is it okay to record?" Write down the yes or no with the date.

## Session plan (about 20 minutes)

| Min | Step | Notes |
|---|---|---|
| 0-3 | Welcome, consent, which screen reader and browser, how often they do online forms | Do not demonstrate the tool yet |
| 3-9 | **Task A, their own way:** "Renew the tenancy on this practice site using these details" (give the fictional details by voice or by sharing the text) | Participant uses their own screen reader on `testsite/index.html`. Time it. Do not help unless they ask or are stuck for 3 minutes |
| 9-15 | **Task B, with IndependenceOS:** same task on a different practice variant, using Mission Control (`python app.py`) | Let them use keyboard, voice or both. Time it. Note every moment of confusion |
| 15-18 | Questions (below) | Ask open questions first, ratings second |
| 18-20 | Anything else, thanks, how the incentive reaches them | |

Alternate which task comes first between participants (A then B, B then A), so practice does not favour one.

## What to record for each participant

| Measure | How |
|---|---|
| Completed Task A / Task B? | Yes / No / needed help (say what help) |
| Time for each task | Stopwatch, from "go" to the confirmation page |
| Errors or wrong turns | Count and short note each |
| Did the tool ask before anything important? Did they notice? | Observe, then ask |
| Did the tool do anything they did not expect or want? | Open question, write it verbatim |
| Ease of each task, 1 (very hard) to 7 (very easy) | Ask after each task |
| "I trusted the tool to act for me", 1 to 7 | Ask after Task B |

## Questions after the tasks

1. What was it like to do the form on your own? What was hardest?
2. What was it like with the tool? What worked, and what didn't?
3. Was there a moment you weren't sure what the tool was doing? What would have helped?
4. Was there a moment you felt you were not in control? When?
5. When it asked your permission, was the question clear? Would you want more detail, less, or the same?
6. Would you use something like this for a real service? Which one? What would stop you?
7. What should I change first?

## After the session

- Write notes the same day; keep direct quotes exact and mark paraphrases.
- Report all participants, including the ones for whom it failed or who preferred their own way.
- Do **not** report percentages from so few people. Say "3 of 4 completed with the tool", with the numbers.
- Fix the top problem, then, if you can, re-test with one or two of the same people.
- Keep recordings private and delete them when you promised.

## What counts as a good result

A clear picture of where it helps and where it hurts, with quotes. A single participant saying "I would never have finished this alone" is valuable; so is one saying "it asked too many questions." Both belong in your submission.
