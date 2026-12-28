# Reading aloud

What was spoken is answered aloud, by itself. What was typed or touched stays silent until the button *Read aloud* at the answer is touched. Another touch ends it, and so do the next
question and closing the panel. Nothing else ever makes a sound: no warnings, no notices.

It works on the machine alone, without internet, in all 33 languages, and costs nothing. The voices are fetched once, by the driver; without them everything is as before, only silent.

## Which voice

Every free voice that could be found was given eight answers to read, and whisper large-v3-turbo wrote down what it understood. Told are the wrong letters of 100. They count the mistakes
of the recogniser, too: it is a comparison, not a mark. The same voice reads a little differently each time, and gets up to 1 of 100 more or less.

| Language | Supertonic 3 | the best of Piper | Language | Supertonic 3 | the best of Piper |
|---|---|---|---|---|---|
| Bulgarian | **2.0** | 3.6 | Norwegian | | **0.5** |
| Chinese | | **9.6** | Polish | **0.5** | 0.5 |
| Croatian | **1.3** | | Portuguese | **1.5** | 10.1 |
| Czech | **1.1** | 2.3 | Portuguese (Brazil) | **1.1** | 1.7 |
| Danish | **3.0** | | Romanian | **0.8** | 2.1 |
| Dutch | **0.9** | 1.2 | Russian | **2.2** | 4.6 |
| English | **0.6** | 0.2 | Serbian (as Croatian) | **0.4** | |
| Estonian | **2.6** | 3.8 | Slovak | **1.9** | 6.6 |
| Finnish | **1.6** | 2.2 | Slovene | **1.8** | 3.2 |
| French | **1.4** | 1.3 | Spanish | **0.6** | 2.0 |
| German | **0.7** | 2.5 | Swedish | **1.2** | 1.4 |
| Gujarati | | **47.4** | Tamil | | **17.2** |
| Hungarian | **0.8** | 2.5 | Turkish | **1.1** | |
| Italian | **0.8** | 2.5 | Ukrainian | **1.9** | 2.7 |
| Japanese | **7.1** | | Urdu | | **8.1** |
| Latvian | **2.3** | 13.2 | Vietnamese | 9.5 | **4.8** |
| Lithuanian | **2.2** | | | | |

Bold is what reads it. In Gujarati, Tamil and Urdu the recogniser itself is weak: of people who read a text to it (FLEURS, 8 to 20 sentences) it got 74.5, 17.2 and 9.3 of 100 letters wrong, no
fewer than of the made voices. So these are not understood worse than people are, as far as this can be measured.

So 27 languages have one voice, [Supertonic 3](https://huggingface.co/Supertone/supertonic-3), 145 MB for all of them together, and six have one of
[Piper](https://github.com/OHF-Voice/piper1-gpl), 21 to 77 MB. All are women's voices but the Norwegian and the Chinese one: there is no other that may be used. Which one, from where, with size, SHA-256,
licence and maker: [knowledge/voices.json](../knowledge/voices.json), written by [trial/voices.py](../trial/voices.py).

**Licences.** Supertonic 3 is under BigScience Open RAIL-M: free to use and to pass on, also in products, but not for the harmful uses that it lists, and whoever gets the voice must get
these terms. What is fetched is the small form of it (8 bit) that the makers of [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) put on Hugging Face; the file `LICENSE` there is only that of the
program, so the licence of the voice has to be named beside the button. The Piper voices are CC0, MIT, CC-BY and CC-BY-SA; the last two want the
maker's name to be shown.

## How it is made

`service/aoa/aloud.py` cuts the answer into sentences, takes out what is only for the eye (quotation marks, arrows, slashes) and has `service/aoa/voice.py`, a process of its own, say them one after
the other. The page plays the first while the second is being made. The process is ended 20 seconds after the last word, and at once when somebody asks something: hearing needs the memory.

`voice.py` needs nothing but Python and two packages of Debian, which it calls directly: ONNX Runtime (`libonnxruntime1.21`, MIT) works the networks out, eSpeak NG (`libespeak-ng1`, GPL-3.0-or-later)
writes the words in phonetic letters for the Piper voices. The rest of Piper is not needed, nor any program from elsewhere.

## How quick

On the economical cores of a laptop's processor (i9-13900H), which are of the same kind as those of an N100, 4.1 GHz here and 3.4 there, two threads:

| | Until the voice is loaded | The first sentence is ready after | Time for a sentence, as a share of how long it lasts |
|---|---|---|---|
| Supertonic 3 | 1.3 s | 2.8 s, a sentence of 72 letters | 0.46 |
| the same with 3 steps instead of 5 | | 1.8 s | 0.31 |
| Piper | 1.7 s | 0.7 s | 0.21 |

- On the whole laptop, in the browser, the first sound came 2.5 to 3.5 s after the touch, with starting the voice.
- After a spoken question the voice is loaded while the answer is looked up, and the first sentence is cut at a comma when it is longer than 60 letters, so that the first words come sooner.
- When a sentence took more than 0.8 of the time that it lasts, the next ones are made in 3 steps: 2 to 3 more letters of 100 are wrong then, but it does not stop between two sentences.
- While it speaks it takes 253 MB of memory at most, a Piper voice 162 MB. With less than 450 MB free there is no voice, only the text.

## Its own voice and its name

The microphone may be open for "Agronika" while it reads aloud. Its voice in all 33 languages, 51 minutes, was played to the listener:

| | in a quiet room | in the cab |
|---|---|---|
| woke by mistake | 18 | 38 |
| **with the stricter limit that holds while it reads** | **5** | **17** |

When it wakes, the voice gets softer for a moment, the recogniser looks whether it was called, finds no name, and it reads on: nothing opens. Of real calls 89 of 100 pass the stricter limit in
the cab, instead of 96. That is without the voice in the background; how well one can call it while it is speaking is not measured. A touch always ends it.

## Does it disturb the steering?

`node tests/panel.mjs --steering <rig>`, as in [PLAN-MIND.md](PLAN-MIND.md): the guidance program's own steering code keeps to the clock, two hundred rounds a second for a minute, on some of the
economical cores alone, and one answer after the other is read aloud without any pause.

| | Rounds more than 10 ms late, of 12,100 | More than 50 ms | The latest |
|---|---|---|---|
| Four economical cores, the steering alone | 1 | 0 | 11 ms |
| beside the page, nobody asks | 1 | 0 | 10 ms |
| the helper asked without a pause | 0 | 0 | 9 ms |
| **reading aloud without a pause** | **6** | **0** | **20 ms** |
| Two economical cores, the steering alone | 13 | 0 | 18 ms |
| beside the page, nobody asks | 11 | 0 | 19 ms |
| the helper asked without a pause | 42 | 0 | 29 ms |
| **reading aloud without a pause** | **171** | **0** | **29 ms** |

With four such cores the steering does not notice it. With two, one round of 70 comes more than 10 ms late while it speaks, none more than 29 ms, and that is more than a typed question does there. It speaks
without falling behind on both: 0.43 and 0.48 of the time that a sentence lasts. That holds as long as the steering goes before the others, see there.

## Not known

- How it sounds in a cab: whether it is loud enough beside the engine, on the loudspeaker of a real tablet.
- Whether native speakers like the voices. Only a recogniser listened to them.
- How quick it is with Debian's own ONNX Runtime. The numbers above are from the same version, 1.21, built by its makers.
