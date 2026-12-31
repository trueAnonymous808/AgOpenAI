# AgOpenAI design

> Status, 27 December 2026: approved by the owner. Built in the order below; what is ready stands in the README. Step 3 was made smaller: the Worker only turns
> speech into text, and the machine looks the answer up itself ([PLAN-SPEECH.md](PLAN-SPEECH.md)).

## What it is for

A farmer in the cab, with AgOpenOS on the screen, has a question or can not find something. AgOpenAI answers it, in the
language the farmer speaks, while the work goes on. The owner's words: it "would help the farmer during AgOpenOS if he has
some question or does not find something, he could talk to it", "in any language".

**Goals**

- Talk, type or touch a ready question; a short answer in the same language, as text and, where a voice exists, aloud.
- Works without internet for the usual questions, in all 33 languages of AgOpenOS.
- Says what is wrong with this machine *now*, from what the machine measures, not from a guess.
- Free for the farmer, and no registration.

**Not goals**

- Doing anything by itself. Since 31 December it operates the steering, the sections and more, but only what the driver said or touched: [PLAN-DEEDS.md](PLAN-DEEDS.md). A setting of the steering it
  proposes may be put in, but only by the driver's own touch, and one touch puts the old one back.
- No speaking by itself, no warnings aloud, no log of service work, no fault report.
- No general chat. Questions that have nothing to do with the terminal get a friendly "I only know this terminal".
- No firmware, agronomy, spraying doses or road law.

**It has failed if** it slows the guidance, gives a wrong answer with confidence, or sends what the farmer did not agree to.

## Approaches

| Way | For | Against |
|---|---|---|
| Internet only | Least to build; free questions in nearly any language | Mute without internet, which is common in fields. About 375 questions a day free, for all machines together |
| On the machine only | Works anywhere, nothing leaves the machine | 490 MB and more to download; its speech recognition covers 24 of the 33 languages; weak tablets steer at the same time |
| **Mixture (chosen by the owner)** | The usual questions work anywhere; the rest with internet | Two parts to build and to keep in step |

## What the driver sees

> Since 31 December 2026 the panel looks different, and operates the machine, too: [PLAN-DEEDS.md](PLAN-DEEDS.md). What it can do is as below.

A button in the strip at the left, on every page, with a **?** and since 31 December with a sign of its own. It opens a panel over the page; the map stays visible beside it.

```
+----------------------------------+
|  Ask                           X |
|  [ (mic)  Touch and speak ]      |
|  [ type here ...           ] [>] |
|  Why does it not steer?          |
|  No correction (NTRIP)?          |
|  How do I load my old fields?    |
+----------------------------------+
|  "Why does it not steer?"        |   what it understood
|  No line is chosen. Touch the    |
|  AB button below, choose one.    |
|  [ Show me ]  [ Read aloud ]     |
+----------------------------------+
```

1. **Touch and speak**, 15 seconds at most. Recording stops by itself when the question is over, or with another touch. The button is only there with a microphone,
   and in a language that the machine or the internet hears well enough. Or **call it by its name**, "Agronika", without any touch, where the machine hears by itself
   and the driver has switched that on: [PLAN-NAME.md](PLAN-NAME.md).
2. **Type**. It works without internet. The terminal's on-screen keyboard has the letters a to z only, so the panel brings letters of its own
   for Bulgarian, Russian, Ukrainian, Gujarati, Tamil and Urdu. Japanese and Chinese need more than a keyboard: there one speaks or
   touches a ready question.
3. **Ready questions**: three that fit the machine's state come first, for example the correction when it is missing. Below them all ready
   questions by topic.
4. The answer: what it understood, then three short sentences at most, then **Show me**, which opens the page that helps: a
   page of *System*, or the guidance page with the picture of the button to look for in the answer.
5. **Read aloud**. A spoken question is answered aloud by itself; a typed one only when the button is pressed. One touch stops it.
   The volume is the machine's. While a warning tone of the program sounds, the tone is never made quieter.

**The first time** it wants to use the internet it asks once: what you say or type goes over the internet to a computer of
Cloudflare to be understood, and is not kept. *Yes* / *No, only without internet*. It can be changed under
System > Service. With *No* nothing is ever sent.

## Parts

```
page (ask.js) --> AgOpenOS server.py --> ask service (unix socket) --> Worker at Cloudflare
                                           ready answers, rules,         speech -> text,
                                           search, voices                match, language model
```

| Part | What it does | Made with |
|---|---|---|
| `knowledge/` | Ready questions and answers in 33 languages, the English guide in sections, the names of the pages | JSON and Markdown, checked by tests |
| `service/` | Finds ready answers, works out what is wrong, asks the Worker, makes the voice | Python 3, standard library only, as in AgOpenOS |
| `ui/` | The button and the panel | Plain JavaScript and CSS, as in AgOpenOS |
| `cloud/` | Speech to text, matching, the free answer, the daily limits | One Cloudflare Worker with one Durable Object |
| `trial/` | Measures how well speech is understood, per language and noise | Python |
| `demo/` | The panel with a made-up machine, for any computer | Python |

The service has its own systemd unit, user and socket; `server.py` passes requests on to it, as it already does for *Work together*. So
the page keeps talking only to its own address, and its strict rules (`default-src 'self'`) stay.

### Ready answers

About 100 entries. Each has an id, a topic, some ways to ask it, an answer, a page to open, and optionally a rule. Written in
English from `docs/GUIDE.en.md` of AgOpenOS and `Docs/*.md` of AgOpenWeb, then translated. Names of buttons and pages are not
translated at all: the answer holds a mark for the name, and the machine fills in what the two installed programs' own language files say, in the
language of the terminal. So the answer names what stands on the screen, also after a program update and also when somebody asks in
another language. An entry whose name does not exist in the installed program is not shown. The nightly build warns of it and does not stop.

What a question in the driver's own words means is worked out on the machine by a small network of its own ([PLAN-MIND.md](PLAN-MIND.md)). It was taught for this, runs in the page, and
chooses among the ready answers: so it can choose wrongly, but not make anything up. When it is sure it answers; when it is not it offers up to three to choose from; when it knows of nothing
it says so. It keeps what was asked and answered before in mind, so "and if that does not help?" works, too. Where the page can not run it, or it takes too long, the question is matched as
before: letters without accents, the beginnings of words, and for languages without spaces between words, groups of letters.

### What is wrong now

Rules on the machine, not the language model. They use only what the pages know. Result: one code, with a translated answer.

"Why does it not steer?" follows the program's own source; its order is the reference, and the tests are written from it:

1. **Before the program is asked at all:** it does not answer; this screen is not the operator.
2. **It refuses to switch on** (`ToggleAutoSteerCommand`): no line is chosen; the heading of two antennas does not match; the
   steer wizard is open; a setting it can not steer with.
3. **It was on and went off:** RTK lost for longer than the time set (10 s as it comes; whoever switches it on again steers on without
   RTK), or at once where it is set so; no GPS; too fast or too slow; the switch, pressure or current sensor at the steering; out of the field.
4. **It is on and nothing moves:** the steering module is silent, or says that it does not steer.

A receiver that never had RTK does steer, less exactly, and the answer says that. The program shows the reason of 2 and 3 on its own screen
for a moment; the page passes the last one on, with its time, as a code from the fixed list. Where no rule fits, the answer says so.

The program's page must tell a few more things than today (role, line, AutoSteer, module not steering, the last reason). That is a small addition to
AgOpenOS's `build/agopenweb-aow-language.js`, not to AgOpenWeb.

### With internet

One request, one answer, because field connections are slow:

- **There:** the recording (compressed, about 50 KB at most) or the text; the language; the version of the knowledge; the state as codes from a
  fixed list, such as `gps.float` or `steer.silent`; a random number that is new every day.
- **Never there:** positions, names of fields, networks, vehicles or machines, passwords, addresses. The service builds the request from
  fixed lists, so there is no place for them. What the farmer says himself is sent as he says it; the first question tells him so.
- **Back:** what was understood, and either the id of a ready answer, which the machine shows in its own words, or a free answer
  with the id of a page from the fixed list.

The Worker matches the question to the ready entries in any language with an embedding model. Only when none fits well does it ask the language
model, with the three or four best sections of the guide (1,500 tokens at most) and the state. The model is told to answer only from them, to
say when it does not know, never to advise switching off a safety function, and to leave driving decisions to the driver. The page shows
the answer as plain text, marked as made by a computer.

The Worker is published by hand by the owner, with one command, and holds the knowledge of the last five releases. A machine with an older one gets
ready answers only, and a line that an update helps. The Worker takes no other text to work from. So nobody can use it as a free language model for
something else. It keeps no question and no answer and logs neither.

When it does not answer in 15 seconds, is used up or is out of reach: the best ready answers, and one line that says why.

### The free share

10,000 neurons a day, for all machines on the account together, from midnight UTC. Estimates, to be measured in the trial:

| Kind of question | Neurons | A day |
|---|---|---|
| Spoken (6 s), a ready answer fits | about 5 | about 2,000 |
| Spoken, free answer, 1,500 tokens of guide | about 18 | about 540 |
| Typed on the machine, a ready answer chosen | 0 | no limit |

- 20 questions a day over the internet for each machine, and 60 for each internet address (many phones share one).
- From 8,500 neurons on no more free answers, only understanding speech and ready answers. At 9,800 it says it is used up.
- The counting is in one Durable Object: the day's random numbers and salted hashes of addresses, wiped at midnight UTC.
- The random numbers can be faked, so a person of bad will can use up a day. Then every machine still has its ready answers. Nothing costs
  money: the account stays on the free plan, which refuses instead of billing.

### Voice

Made by the machine itself, by a process that is started for an answer and ended after it. 22 languages have a voice of their own (21 to 77 MB), eleven share one (145 MB).
They are fetched once, when the farmer wants it, from Hugging Face, in a version that is fixed and with a checked SHA-256, and their licences are shown. Which, why and how well: [PLAN-VOICE.md](PLAN-VOICE.md).

### Never in the way of the guidance

The service runs with the lowest processor share (`CPUWeight=10`, guidance has 400; `Nice=19`), 120 MB of memory at most, the voice
260 MB at most and with two threads. With less than 450 MB free it does not read aloud; on a machine with 2 GB that
may be always, and the answer is then text. It is ended first when memory is short. If it dies, only the panel
says so. AgOpenOS's own test on a weak machine must pass with questions being asked, and again
with 4 GB, the least the guide asks for, with an answer being read aloud: the steering must not wait.

## Languages

The same 33 as AgOpenOS. The texts of the panel, the ready questions and the answers are translated by machine and checked by tests for
button names and length; no native speaker has checked them, and the README says so. Right to left for Urdu. In the free answer the
language is the one of the terminal, or the one spoken when it is another. Speech is tried per language and only
switched on where it is good enough.

## Trial of speech

The question: does the right answer come up when someone speaks in a cab? Not the number of wrong words, but the right entry.

- **Languages:** Hungarian, English, German, Polish, Romanian, Turkish, Ukrainian, Tamil and Chinese first, then the others.
- **Speech:** 20 questions of this subject in each language, five ways each (voice, speed), spoken by free voices, and real people where we have them (the owner in Hungarian).
  Beside them open recordings of real speakers for the general level.
- **Noise:** quiet, and tractor cab noise mixed in at three levels.
- **With:** the same open speech model that the Worker uses, run on the owner's computer, so the trial needs no account and uses up no free share, with and without a list of the subject's words (RTK, AB line, headland).
- **Good enough:** the right entry is first or offered among three in 85 of 100 at the middle noise, a closed cab at
  work. It is measured again when all 100 entries are there, and that result counts. Below that the language gets typing and ready
  questions only.
- Later, with the account, a second trial picks the cheapest language model that answers 40 test questions in these languages right and says "I do not know" to ten that the
  guide does not cover.

A made-up voice is easier to understand than a real one, so a good result is only a first sign. The README says what was tried and how.

## Order of building

1. The trial of speech, with the first 20 ready entries. It tells whether talking is worth building, and in which languages.
2. Without internet: all ready answers, the rules, the search, the panel, the demo. In English and Hungarian, then all 33.
3. The Worker, and asking by speech and free text. From here on the account at Cloudflare is needed.
4. Reading aloud.
5. The note for AgOpenOS, and its trial in the virtual machine, together with the session that looks after AgOpenOS.

Each step is usable by itself. Later, not now: a ring on the map page around the button that was asked for; speech recognition on the
machine for strong tablets.

## What AgOpenOS has to change

- Take the release of this repository into the image: service, knowledge, panel, and the two packages for the voice.
- `server.py`: pass `/api/ask` on, with room for the recording (today a request may have 64 KB).
- The strip gets the **?** button; the page tells the service the state.
- Chromium's rules: the microphone only for `http://localhost:5180`. Today it is blocked everywhere.
- The program's page tells role, line, AutoSteer and the last reason why it went off or did not switch on.
- The address of the Worker in a file, as for fault data. Without it everything that needs internet stays hidden.

## What the program found out by itself

Added on 28 December, as the owner wished: the helper is not only for questions. The guidance program already measures the tractor and tunes its steering; the helper
tells it in plain words and shows by a silent dot that there is something to look at (`service/aoa/findings.py`). It does not speak without being asked. Learning by itself stays
with the program's tuning, which goes in small steps and takes back what was worse.

## What it finds out itself

Added the same day, with the owner's goal ([PLAN-MIND.md](PLAN-MIND.md)): asked why the tractor weaves, it looks at how it drove and names the likeliest cause (`service/aoa/steer.py`,
[steer/README.md](../steer/README.md)). Where settings are at fault it proposes better ones, with what it expects of them. **It sets them only when the driver touches the button for it**,
only five of them, within the program's own limits, and offers to put the old ones back when it did not help. Nothing else is ever changed by it.

## Tests

- **Knowledge:** every language has every entry; the marks for names fit both programs; pages exist; no answer is too long.
- **Search:** at least 9 of 10 typed test questions find their entry among three hits, in each language that can be typed.
- **Rules:** each reason of the program gives its code, and of several faults the one that comes first in the list above.
- **Privacy:** a machine with made-up names, positions and passwords everywhere; none of them is in the request.
- **Worker:** limits, used up, an unknown version, a broken recording, a guide text that tries to give orders, a question that does.
- **Page:** in a browser with the made-up machine, in Hungarian, English, Urdu and Chinese, on 1280 x 800 and 800 x 1280.
- The guidance program itself is never started for these tests on the owner's computer.

## Left to the builder

The names of files, the form of the JSON, the exact matching, the colours (those of AgOpenOS), and the choice of the speech and language models by the trial.

## To check before relying on it

- Prices, limits and models at Cloudflare ([pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/), read on 27 December 2026).
  Whether the free plan wants a payment card is not stated there.
- That its speech model takes the browser's compressed recording: the documentation only says "base64 encoded audio". If not, the page sends WAV
  (16 kHz, mono, 16 bit: 32 KB a second), and the time to speak gets shorter on slow connections.
- The free plan gives a Worker 10 ms of processor time for a request, a Durable Object 30 s
  ([limits](https://developers.cloudflare.com/workers/platform/limits/), [Durable Objects](https://developers.cloudflare.com/durable-objects/platform/limits/)).
  Matching is done in the Durable Object if 10 ms is too little.
- The licence of each voice.
