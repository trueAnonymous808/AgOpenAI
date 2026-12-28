# Plan of step 3: asking by voice

**Goal:** hold a button, speak, get the ready answer, in every language that is heard well enough. See [DESIGN.md](DESIGN.md).
The button is not held any more since the helper has a name: one touch starts it, silence ends it ([PLAN-NAME.md](PLAN-NAME.md)).

**Smaller than the design, on purpose.** The Worker only turns the recording into text. The answer is looked up on the machine, with the search that
the [trial](TRIAL.md) measured. So the state of the machine is not sent, the Worker needs no knowledge and no version of it, and it never has to be
published again because of a new answer. Matching by meaning and free answers come later: which limits and which language model are good can only be
measured with the account. Reading aloud is step 4.

| File | What it does |
|---|---|
| `cloud/worker.js` | `POST /v1/hear`: a WebM/Opus recording of 96 KB at most, `X-Lang`, `X-Day` (16 hex digits) -> `{"text"}`; 429 when the day's share is used up |
| `cloud/worker.js`, class `Day` | Counts: 20 a day for a machine, 60 for an internet address, 1,200 for all. Salted hashes only, wiped at midnight UTC |
| `service/aoa/cloud.py` | `hear(address, sound, lang, day)` -> text, or `Away("offline" / "used-up" / "failed")` |
| `service/aoa/helper.py` | `{"do": "hear", "sound": base64}` -> `{"heard", "hits", "answer"?}` or `{"sorry": why}`; `open` says in `"speak"` whether and where the language can be heard (`knowledge/speech.json`) |
| `service/aoa/serve.py` | One thread for each request: a slow connection must not keep the ready answers waiting |
| `ui/ask.js` | The button, the first question whether the internet may be used, the recording, what was heard |
| `trial/chrome.mjs` | The whole way in a real browser, with made speech as its microphone; the Worker's own code with whisper.cpp in place of Cloudflare's model |

**Added on 28 December, as the owner wished: both ways together.** The [trial](TRIAL.md) showed that a recogniser small enough for a tablet hears nearly as well. So the machine
itself comes first, `service/aoa/local.py`, and the Worker only helps where that can not. The service says at `open` who will hear, `"speak": "here"`, `"far"` or
`null`; the page records WAV for the one and WebM for the other, and the service refuses the wrong kind, so a recording made for the machine never goes out. There is no
falling back from one to the other for the same recording.

**Rules:** nothing said is written down or logged, on the machine or in the Worker. The microphone is open only while the button is held. Nothing is sent before *Yes*.
Python's and the browser's own library only. No position, field, name or state goes out.

**Likely to bite, each with a test:** the button let go before the microphone is ready; a touch instead of a hold; the panel closed while recording; an answer
that comes after the next question; no microphone, or one that is forbidden; no internet, or a server that never answers; noise without words.
