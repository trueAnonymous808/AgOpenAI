# Reading aloud

What was spoken is answered aloud, by itself. What was typed or touched stays silent until the button *Read aloud* at the answer is touched. Another touch ends it, and so do the next
question and closing the panel. Nothing else ever makes a sound: no warnings, no notices.

It works on the machine alone, without internet, in all 33 languages, and costs nothing. The voices are fetched once, by the driver; without them everything is as before, only silent.

## Which voice

First one voice, [Supertonic 3](https://huggingface.co/Supertone/supertonic-3), read 27 languages: a recogniser made the fewest mistakes with it. Then a Hungarian heard it and said that it sounds as if
a foreigner spoke. That is no wonder: the same speaker speaks 31 languages. Of the voices that were taught by a Hungarian this listener liked berta best, though the recogniser gets more of its letters wrong. That
is one listener in one language, but it is the only ear there was; two ways of measuring an accent (a network that recognises languages, on whole answers and on pieces of 1.5 seconds) gave the
foreign voice as good marks as the native ones, and better ones than people.

So the rule is now: a voice that was taught by people who speak the language, from [Piper](https://github.com/OHF-Voice/piper1-gpl), when it may be used and when the recogniser gets at most 2 letters of 100
more wrong than with Supertonic 3. These voices are also quicker, need less memory and are free of conditions, or nearly so. That is 22 languages, 21 to 77 MB each. The other eleven share
Supertonic 3, 145 MB: for Croatian, Danish, Japanese, Lithuanian, Portuguese, Serbian and Turkish there is no such voice that may be used, and in Bulgarian, Estonian, Latvian and Slovak it is understood too badly.

Told are the wrong letters of 100 in eight answers, written down by whisper large-v3-turbo. They count the mistakes of the recogniser, too: it is a comparison, not a mark. The same voice reads a little
differently each time, and gets up to 1 of 100 more or less.

| Language | Supertonic 3 | the best of Piper | Language | Supertonic 3 | the best of Piper |
|---|---|---|---|---|---|
| Bulgarian | **1.7** | 4.1 | Norwegian | | **0.8** |
| Chinese | | **6.6** | Polish | 0.6 | **0.7** |
| Croatian | **1.6** | | Portuguese | **0.7** | 10.1 |
| Czech | 0.5 | **1.2** | Portuguese (Brazil) | 0.6 | **1.4** |
| Danish | **1.4** | | Romanian | 0.7 | **0.7** |
| Dutch | 0.9 | **1.2** | Russian | 2.5 | **3.9** |
| English | 0.4 | **1.8** | Serbian (as Croatian) | **0.6** | |
| Estonian | **1.9** | 4.8 | Slovak | **1.5** | 4.9 |
| Finnish | 2.0 | **2.0** | Slovene | 1.7 | **2.6** |
| French | 0.8 | **2.3** | Spanish | 0.6 | **2.6** |
| German | 1.2 | **0.8** | Swedish | 1.4 | **2.0** |
| Gujarati | | **49.7** | Tamil | | **17.1** |
| Hungarian | 0.8 | **2.5** | Turkish | **0.8** | |
| Italian | 0.8 | **2.1** | Ukrainian | 2.5 | **2.3** |
| Japanese | **3.3** | | Urdu | | **7.0** |
| Latvian | **2.0** | 13.2 | Vietnamese | 9.5 | **4.1** |
| Lithuanian | **2.5** | | | | |

Bold is what reads it. In Gujarati, Tamil and Urdu the recogniser itself is weak: of people who read a text to it (FLEURS, 8 to 20 sentences) it got 74.5, 17.2 and 9.3 of 100 letters wrong, no
fewer than of the made voices. So these are not understood worse than people are, as far as this can be measured.

Some are men's voices, some women's: there was not always a choice. Which one, from where, with size, SHA-256, licence and maker: [knowledge/voices.json](../knowledge/voices.json), written by
[trial/voices.py](../trial/voices.py).

**Licences.** Supertonic 3 is under BigScience Open RAIL-M: free to use and to pass on, also in products, but not for the harmful uses that it lists, and whoever gets the voice must get
these terms. What is fetched is the small form of it (8 bit) that the makers of [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) put on Hugging Face; the file `LICENSE` there is only that of the
program, so the licence of the voice has to be named beside the button. The Piper voices are in the public domain, CC0, MIT, Apache-2.0, CC-BY and CC-BY-SA; the last two want the
maker's name to be shown.

## How it is made

`service/aoa/aloud.py` cuts the answer into sentences, takes out what is only for the eye (quotation marks, arrows, slashes) and has `service/aoa/voice.py`, a process of its own, say them one after
the other. The page plays the first while the second is being made. The process is ended 20 seconds after the last word, and at once when somebody asks something: hearing needs the memory.

`voice.py` needs nothing but Python and two packages of Debian, which it calls directly: ONNX Runtime (`libonnxruntime1.21`, MIT) works the networks out, eSpeak NG (`libespeak-ng1`, GPL-3.0-or-later)
writes the words in phonetic letters for the Piper voices. The rest of Piper is not needed, nor any program from elsewhere.

## Names, short words and sounds

A native voice alone was not enough: "the AB line is said oddly". There were three causes, and none of them was the voice.

- **Short words and foreign names.** AB, NTRIP, IMU, WiFi or AgShare were read as if they were words of the language, or as English ones. [knowledge/spoken.json](../knowledge/spoken.json) says for each of
  the 33 languages how people there say them, in the letters of that language: "AB" is "ábé" in Hungarian. Only the ear gets this; the answer on the screen stays as it is. The signs ▶ and … and brackets
  are no longer read out, either.
- **Two vowels that are one sound.** The newer Piper voices learnt pairs like the "au" in German "braucht" as one sound with a number of its own. They got two, and said "beaucht".
- **An older eSpeak NG.** It writes the words in phonetic letters, and the voices learnt from a newer version than the 1.52 that Debian has. Some sounds are written differently now, and what a voice never
  met it says wrongly. `letters` in `voices.json` are patterns that make the new letters of the old. Compared with the letters of Piper 1.9.2 itself for all that Agronika can say, 92 to 100 of 100
  sentences are now the same; before it was 9 in Italian, 34 in Romanian, 61 in German and 91 in Hungarian. Brazilian Portuguese changed the most: 97 of 100 letters are right, and were 87.

The voices for English, Slovene, Swedish and Urdu were taught by others, who do not tell which sounds they met: these get the letters of eSpeak NG as they are. A slower pace was tried, too: understood no better.

## How quick

On the economical cores of a laptop's processor (i9-13900H), which are of the same kind as those of an N100, 4.1 GHz here and 3.4 there, two threads:

| | Until the voice is loaded | The first sentence is ready after | Time for a sentence, as a share of how long it lasts |
|---|---|---|---|
| Supertonic 3 | 1.3 s | 2.8 s, a sentence of 72 letters | 0.46 |
| the same with 3 steps instead of 5 | | 1.8 s | 0.31 |
| Piper | 1.7 s | 0.7 s | 0.21 |

- On the whole laptop, in the browser, the first sound came 2.5 to 3.5 s after the touch, with starting the voice.
- After a spoken question the voice is loaded while the answer is looked up. With Supertonic 3 the first sentence is cut at a comma when it is longer than 60 letters, so that the first words come sooner; a
  Piper voice is quick enough to say it whole, which sounds better.
- When a sentence of Supertonic 3 took more than 0.8 of the time that it lasts, the next ones are made in 3 steps: 2 to 3 more letters of 100 are wrong then, but it does not stop between two sentences.
- While it speaks it takes 253 MB of memory at most, a Piper voice 162 MB. With less than 450 MB free there is no voice, only the text.

## Its own voice and its name

The microphone may be open for "Agronika" while it reads aloud. Its voice in all 33 languages, 45 minutes, was played to the listener:

| | in a quiet room | in the cab |
|---|---|---|
| woke by mistake | 16 | 22 |
| **with the stricter limit that holds while it reads** | **3** | **7** |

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
| **reading aloud without a pause**, Supertonic 3 | **6** | **0** | **20 ms** |
| **the same**, Berta of Piper | **0** | **0** | **4 ms** |
| Two economical cores, the steering alone | 13 | 0 | 18 ms |
| beside the page, nobody asks | 11 | 0 | 19 ms |
| the helper asked without a pause | 42 | 0 | 29 ms |
| **reading aloud without a pause**, Supertonic 3 | **171** | **0** | **29 ms** |
| **the same**, Berta of Piper | **0** | **0** | **7 ms** |

With four such cores the steering does not notice it. With two, one round of 70 comes more than 10 ms late while Supertonic 3 speaks, none more than 29 ms, and that is more than a typed question does there.
Beside a Piper voice none does. Both speak without falling behind: Supertonic 3 needs 0.43 and 0.48 of the time that a sentence lasts, Berta 0.24 and 0.29. That holds as long as the steering goes before the
others, see there.

Berta was measured on another evening, with other work on the computer. In that run typed questions without a pause disturbed two cores more than in the table: 35 rounds more than 10 ms late, 13 of them more
than 50 ms, 111 ms at most. Whether that was the other work is not known.

## Not known

- How it sounds in a cab: whether it is loud enough beside the engine, on the loudspeaker of a real tablet.
- Whether native speakers like the voices, and whether the names are said as they say them. Only one listened, to the Hungarian ones; in the other languages it was a recogniser alone.
- How quick it is with Debian's own ONNX Runtime. The numbers above are from the same version, 1.21, built by its makers.
