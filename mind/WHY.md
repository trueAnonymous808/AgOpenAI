# Sentences to learn from that ask "why"

Read the first part of [WAYS.md](WAYS.md): who the sentences are for and how they have to sound. **Do not open** `trial/`, `tests/` or `mind/exam/`.

The lessons describe what is wrong ("it weaves"), but hardly any **asks why**. The only entry with "why" in it is `no-steer` ("Why does it not steer?"). So "why does the tractor weave?" was taken
for `no-steer`, in many languages. These sentences put that right.

Write `mind/why/<lang>.json` (UTF-8, valid JSON) with two parts:

1. `"asked"`: `{id: [3 sentences]}` for these 45 ids, for `weaves`, `slow-steer`, `beside-line` and `no-steer` 6 each:
   `no-steer` `no-gps` `no-ntrip` `modules` `sections` `weaves` `slow-steer` `beside-line` `steer-reverse` `steer-speed` `pass-gap` `implement-line` `learn-field` `grey-buttons` `ntrip-login`
   `map-shifted` `wrong-heading` `rtk-off-time` `simulator` `satellites` `no-turn` `turn-size` `overlap` `section-timing` `hydraulic` `isobus` `hard-edge` `tool-offset` `hitch` `wifi-fails`
   `loose-contact` `volume` `brightness` `size` `language` `units` `clock` `frozen` `battery` `touch-test` `storage-full` `too-hot` `white-map` `rotate` `pin`
   First read the ways to ask and the answer of the entry in `knowledge/lang/<lang>.json` (and `en.json`). Then ask for the **reason** of just that trouble, as a farmer would:
   - the first one short and plain, 2 to 5 words, naming the tractor, the machine or the implement ("why is the tractor weaving"), without a question mark;
   - the second with **another word for "why"** (what makes it.., how come.., what is the reason that.., what can cause it when..), whatever that language really has;
   - the third as one talks, 7 to 15 words, "why" somewhere in the middle or at the end.
   With 6, the next three say the trouble with other verbs. Use the everyday verbs of the language for weaving, wandering, hunting; more than one of them.
   Every sentence must belong to its entry only.
2. `"unknown"`: 20 that ask why, but that **no** entry answers: 8 about tractors and implements (engine, smoke, gears, tyres, brakes, hydraulics leaking), 6 about crops, weather, prices and animals,
   6 about anything else in the world.

Write them yourself in each language, as a native farmer says it; no translation word by word, no translation program, no script that puts them together. None of them may stand in
`knowledge/lang/<lang>.json`, `mind/ways/<lang>.json` or `mind/more/<lang>.json`. At the end check with a small script outside the repository: valid JSON, all 45 ids, 3 (or 6) different
sentences each, no sentence in two entries, 20 unknown.
