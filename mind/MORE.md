# More sentences to learn from: what lies close together, what nothing answers, and what leans on the answer before

Read [WAYS.md](WAYS.md) first: who the sentences are for, how they have to sound, and what must stay closed (`trial/`, `tests/`, `mind/exam/`). There is a file `mind/ways/<lang>.json`
for each language already. The helper has learnt from it, and three things still go wrong too often. You write **new** sentences for these three, none of which stands in
`mind/ways/<lang>.json` or `knowledge/lang/<lang>.json` in the same or nearly the same words.

Write `mind/more/<lang>.json` (UTF-8, valid JSON) with three parts:

1. `"asked"`: `{id: [8 sentences]}` for these 28 ids, group by group, because the helper mixes up the ones within a group:
   `overlap` `pass-gap` `tool-offset` | `night` `brightness` | `contour` `curve` `line-from-edge` `boundary` | `work-log` `area-done` | `own-wifi` `wifi` `phone` `mobile` |
   `steer-speed` `no-steer` `steer-off` | `new-field` `open-field` `go-on` | `line` `choose-line` `delete-line` | `weaves` `slow-steer` `beside-line` | `hitch`.
   Read the answers of a whole group first and make clear to yourself what the farmer must want so that exactly this answer helps him. Then write sentences in which that one thing can be
   heard, though not by naming the button. Half of them short (3 to 7 words), half of them as one describes a situation.
2. `"unknown"`: 240 sentences that **no** entry answers. The helper must learn to say "I do not know that" instead of giving some answer. All different in subject and form:
   - 60 about farming, weather, prices, animals, law, engines, hydraulics, tyres, implements, money, neighbours;
   - 80 that sound as if they belonged here but are answered nowhere: other makes of terminals and receivers, fitting and wiring of parts, what things cost, licences, driverless work, yield maps,
     variable rate, drones, cameras, printers, calls, music, games, programs that do not exist here, how GPS works, how accurate it is, who made this, what language it is written in;
   - 40 that are not meant for the helper at all: talk in the cab, on the phone or to a dog, half sentences, a line from the radio news;
   - 40 about anything in the world: cooking, football, history, family, sums, travel, greetings, thanks, swearing (mild), jokes;
   - 20 with a word that an entry uses in another meaning ("the line at the shop", "my field of work", "the boundary dispute with the neighbour", "the update of the subsidy form").
   Look at the list of the 126 entries before you begin. When an entry could really help with a sentence, leave the sentence out.
3. `"follow"`: 150 of `{"after": id, "say": "...", "want": ...}`; what is said can only be understood with the answer of `after`:
   - 70 lead to another entry (`want` is its id; at least 45 different values of `want`, in natural chains: having done this, what would he ask next, or what is the real trouble);
   - 45 say that it did not help, that it is done already, that it is something else, or ask for another idea (`"more"`): "and if that does not help either?", "tried that", "no, still the same",
     "any other idea?", "it is not that", spread over many different `after`;
   - 35 want the same again: slower, shorter, once more, where exactly, which button, "I did not get that", "say that again" (`"same"`), spread over many different `after`.
   Most of them have 2 to 8 words. A sentence that names its whole subject by itself is no use here.

Every sentence as a native farmer of that country would say or type it, with other words and grammar each time; some with typing mistakes, without accents, or as a speech recogniser writes them.
No translation from one language into the next: think anew in each language. Write the sentences yourself, no translation program, no script that puts them together. Write each part as soon as it
is finished. At the end check with a small script outside the repository: valid JSON, 28 ids with 8 different sentences, 240 and 150 different ones, 45 of `more`, 35 of `same`, all ids exist.
