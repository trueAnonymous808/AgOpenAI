# Agronika operates the machine

> 31 December 2026. The owner: "it should not only say it, it should interactively operate the machine and the program, too", and, asked whether what moves the machine should
> start only at a touch or at a word as well: "it shall start at a word, too". This takes the place of "Steering and sections: it never touches them" in [DESIGN.md](DESIGN.md).

## What it is for

"Agronika, switch the steering on." "Five centimetres to the right." "Turn left." The hand stays where it is, and nobody looks for a button. The same by typing and by touch, in all
33 languages.

**It has failed if** something starts that nobody asked for; if it says "done" and it is not; or if it takes longer than the button.

## What it can do

| Deed | The program's own command | Way back |
|---|---|---|
| `steer-on`, `steer-off` | `autosteer.toggle` | the other one |
| `sections-on`, `sections-off` | `section.master` (off: `section.manual`, too, if that is on). One that was switched by its number leaves that button as it is, so each section is looked at, and those that are not so yet are touched one by one | the other one |
| `turns-on`, `turns-off` | `youturn.toggle` | the other one |
| `turn-left`, `turn-right` | `youturn.manualLeft`, `youturn.manualRight` | none |
| `line-left`, `line-right`, with a length or the program's own step | `track.nudgeLeft`, `track.fineNudgeLeft` and so on | the same length the other way |
| `line-here` | `track.snapPivot` | none |
| `line-next`, `line-before` | `track.cycle`, `track.cycleBack` | the other one |
| `contour-on`, `contour-off` | `contour.toggle` | the other one |
| `headland-on`, `headland-off` | `headland.toggle` | the other one |
| `flag` | `flag.placeHere` | none |
| `night`, `day` | `display.toggleTheme` | the other one |
| `sim-on`, `sim-off` | `sim.toggleEnable` | the other one |
| `section-on`, `section-off`, with the number of one | `section.toggle`, or `section.toggleZone` where the implement has zones; on is automatic | the other one |
| `skip`, 1 to 9 rows left out in the turn; `skip-off` | `youturn.skipCycle`, and `youturn.skipToggle` when another way of skipping is chosen | none |
| `pick-on`, `pick-off`: always the nearest line | `track.autoTrack` | the other one |
| `tram-on`, `tram-off` | `tram.cycle` | the other one |
| `line-zero`: the line back to its own place | `track.resetNudge` | none |
| `zoom-in`, `zoom-out`, `flat`, `deep` (from above, tilted) | none: only this screen's own view changes | the other one |
| `sim-go`, `sim-stop`, only while the simulator is on | `sim.speedUp` until 8 km/h, `sim.stop` | the other one |

"One section" can mean the first or any: with the word for one it is asked back. So it is when the number was lost on the way: "switch off x section" does not switch all of them off. And "the third section", "section three" and "3rd" are the same.
"Two sections" is not section two: a number that says how many, right before the word for a section, is asked back. A digit is only where one section and more of them are the same word ("2 szakaszt", but not "2 секцию"). "Skip the third row" is no order at all: three rows are not meant.
"5 cm too far left" tells where the line is and not where it is to go, and "no 3 cm left" is no order, though "section no. 3" is the third one. "Switch on!" is a yes only to "Shall I switch ... on?".

Never: deleting anything, opening or closing a field, settings of the implement, updates, the network, switching the terminal off. They are not in the list, and what is not in the list does not
exist for the program's page. "Stop" is not a deed either on a real tractor: it can not stop one, and nobody may believe that it can. Only the simulator's tractor drives off and stops at a word.

## Rules

1. **Asked.** Only what the driver said after its name or after touching the button, typed, or touched. It never does or proposes anything by itself.
2. **Sure, or it asks back.** A deed is taken only when the *whole* sentence is one of the ways to ask for it: every word counts, so "it does *not* switch the steering on" and "*how* do I switch the
   steering on" are questions as ever. When it only sounds like one, it asks: "Shall I switch the steering on?", and *Yes*, said or touched, does it. "Sounds like": up to three signs in ten are wrong, no
   other deed is as near, and a "not" is where a "not" belongs. What is word for word one of the questions that are ready ("make tramlines") is that question, however near an order may be. For switching the *steering* off nearly is enough: that may never take a second try. One wrong sign in a sentence of twelve or more is let pass, too, for what
   starts neither the steering nor a turn nor the spraying, when every other deed is more than three signs away; and a line is shifted unasked only when the length was heard with it. Inches where all else is metric are asked back. Metres, kilometres and decimetres are no shift: nobody moves a line by 5 m with a word, and "5 m" is as well a 5 cm that was heard badly.
   Where the line *is* ("the line is too far left", "5 cm too far to the right") moves nothing: that is a complaint, and which way it is to go was not said.
   "Nevypni" and "kapatma" are "do not switch off" in one word, two signs away from "switch off": where a language puts the "not" into the word, it is taken out and looked at. And when the one wrong sign is the last of a word, a line is not shifted unasked: "moved the line 5 cm to the left" tells what was.
   Whatever switches the steering, the sections or the turns on with the word "start" is always asked back: "stop steering" was written down as "Start steering." When something that is hardly understood would switch on what is on already, it
   asks whether to switch it *off*. When "on" was said by voice and understood well, and it is on already, nothing is sent: it says that it is on, and then asks the same. From afar "Autopilot **ab**" is written down as "Autopilot **an**",
   and the recogniser is sure of it. The other way round, "off" where it is off, it only says so: a yes that was not meant would start something there.
   "Stop!" is then a *yes*, and "No, stop it!" as well: of the steering, the sections and the turns it can only mean one thing. "Off" and "switch it off" are a yes, "on" is a no. "Start" alone is never a yes.
   A short answer counts only as it is written down for its language, sign by sign, with "please" and the like around it: "leave it on", "not now" and a word that only looks like "yes" switch nothing.
   An order that holds the word for the opposite ("off" in what sounds like "switch on") is not asked about at all: it is a question or nothing.
   "Please don't switch it off" is a *no*, wherever the language puts its "not", with a comma or without one, and it is never cut into "don't" and "switch it off": "Nicht die Lenkung einschalten!" switched it on once, while another question stood there. "You need not" and "I don't want to" are a *no*, too.
   "Yes, in a moment" ("gleich", "zaraz", "straks") is no yes: nothing is switched on while somebody is still on the way to the seat. An answer that names another number or another thing is a new order: "Switch section 3 off?" - "No, section four off" is about number four.
   **In a hurry:** "steering off right now" and "steering off! steering off!" are the order that they hold, said once. What switches the steering, the sections or the turns *on* is asked back then, and so is what is done once each time (a shift, a skipped row, a turn) when it was said twice. A question stays one: "sections off right now?" is asked back.
   **Letting go has many names.** "Kill", "disconnect", "cut", "koble fra", "débraye", "zruš", "отсоедини", "解除" with a word for the steering are "steering off" in all 33 languages, sure and at once.
   When the answer to such a question was not understood, she says so and listens once more, once; then the question only stands there, to be touched. A yes is never guessed.
   "Fine as it is" ("bra så", "taip gerai", "いいです") is a *no*: nothing is switched. And what somebody *has done* is no order: where one letter makes "turn" into "turned" ("gira", "giró"), it is asked back.
   A finger ends the listening: whoever touched *Yes* or *No*, or anything else, is not listened to any more, so nothing is done twice and a *No* can not become a yes. That holds for a call, too, that is still being looked at: whoever closes the
   panel or moves the line with a finger meanwhile has thought better of it. Two things are kept: an order to let go of the steering is done in any case, called, said with the button or typed, and who only touches the button of the microphone, because nothing was to be seen yet, loses nothing.
   **What was done last is what is meant.** An order to let go that is understood late, or after the panel was closed, is done only when the steering has been on without a break since it was given: whoever switched it off and on again meanwhile wants it on. And a
   spoken "yes" does nothing once *Yes* or *No* of that question was touched, or *I said something else*, and that touch counts right behind the last word, too. But "switch the steering off", said while the question was about something else, is no answer to it: it is done whatever was touched.
   And it is done when the link was quiet just as it was understood, when the service failed once, and when it came in a second call right after the first.
   When the sound stood still in the middle of a sentence (a telephone call, the computer slept), what was said before it is as old as it is: after eight seconds it is asked back.
   When the microphone gives nothing for 8 s, she says that it can not be used; "one moment" does not stand there for good.
3. **The program decides.** Agronika sends what the button sends, so every condition of the program holds (a line, the heading, the steer wizard). Only the screen that has the control can do it.
4. **Done is what the program tells back.** Not sent, but so: only when the program's own state says that the steering is on, it says so. Within two seconds (a turn at the headland is looked for first: four), or it says that it did not work, and why, in the
   program's own words when it gave some, or with the answer to the question that fits, such as "Why does it not steer?". What came too late is not done any more: an order that was understood only after eight seconds, spoken or typed, is asked back.
5. **Never the wrong way.** The program's buttons switch over. Agronika looks first how it is: what is on already stays on, and it says so. One deed at a time: a second one that comes while the first is under way waits for it, three seconds at most, and both are told; only "steering off" waits for no other. It sends its one
   touch when it is known that it will switch *off*: right after "on", or after another line, which switches the steering off by itself, it waits until the program has told that back, 0.3 s at most for the line.
   A cab shakes, and a finger touches twice. For 0.4 s after a touch nothing under that finger takes another one: no button of hers that was drawn in between, not the same tile once more, and none of the program's own buttons when the keys or the panel
   went away from over them; a finger that rests counts from when it is lifted. Only the letters of the keys may come as fast as one likes. After *No* it is 0.9 s, for many touch that twice. **The steering that is on is the exception:** a touch on its tile always makes it let go, whatever the tile said a
   moment before and however fast the touches come; only the one right after the touch that switched it on counts as a slip. And none of a row of such touches switches it on again: that takes 0.9 s without any. Any other tile does what it said when the finger came down, or just before: when the steering has let go by itself in that moment, the touch that was to switch it off does not switch it on again.
   **What was understood comes up when it is ready**, and a finger may be on its way to what stood there until then: *Undo* lies where the tile of the steering was, *Yes* where that of the sections was. So what comes up by itself
   takes no touch for 0.6 s, nor one that began before. Nor does the sign, or the cross of the panel, when a call has just opened it. What only refuses or lets go takes a touch at once: the tile of the steering that is on, *No*, *Yes* to "Shall I switch it off?", and *Undo* of "on"; and none of a row of such touches switches it on again. What a touch brings may be touched at once, and *once more* as fast as one likes.
   The tiles stay where they are while the numbers in them change, while nothing is heard of the program (they can not be touched then), and when something comes or goes above them, so a finger that is down on one, or on its way, still counts. The keys stay as long as somebody types. And a question ends with the panel, or with a touch: a "yes" that comes after it was closed does nothing.
   A call that was none (the radio in the cab) takes nothing away: what was said with the button meanwhile, or in answer to "Shall I ...?", is heard after it. So is a real call that comes while the machine looks at the false one.
6. **A way back** stands on the card where there is one. A shift is undone to where the line *was*: the program shifts to the driver's left or right, and after the turn at the end of the field that is the other side of
   the line. When another line is followed by then, there is nothing to undo.
7. **Aloud** only after a spoken word, as with answers.

## In the program itself

`real/` starts AgOpenWeb's own code (26.12.31.3) with its own page and simulator, and a network in memory with a steering module in it: nothing reaches a real module. `node real/deeds.mjs` gives it every order in its own page.
All 37 are done, most within 0.12 s, a turn within 0.4 s. On and off at once, 0 to 200 ms apart: it always ends off. Orders at random, some of them two at once, at any speed (`SEED=5 STEPS=200 node real/deeds.mjs random`), are compared
with what the program does half a second later. What the made-up program had not shown, and is mended:

- **Undo after the turn** shifted the line the same way once more: "10 cm to the right", turned round, *Undo*, and it lay 20 cm off.
- **Contour while it steers**: with nothing to follow the program ends the steering 30 to 85 ms after it says that contour is on. Five times of six it was not told that the steering is off. Now it looks 0.6 s longer.
- **A line that is not followed.** In contour mode the program hides its buttons for the line; the orders went through all the same, "done", and the line would have lain wrong when contour was off again. Now they are refused.
  "Bring the line here" said "done" when there was no line at all.
- **Steering that does not stay on.** With contour on and nothing to follow the program takes the steering on, and drops it 0.1 s later (once 0.26 s). "The steering is on" was told, and nobody steered. Now it is told when it has
  stayed on for 0.6 s; if not, that it did not work, and why: "no line, choose one" would have been of no use here, so there is a reason of its own, in every language.
- **A quiet link.** The program calls its link quiet when nothing came for 0.8 s, and gives it up after 2.5 s. An order in between was refused at once, "steering off" as well. Now it waits, 1.5 s at most, for the next word of the
  program, and not only for the link: the program lets go of the steering by itself after 1.5 s of silence, and a touch of the button by what stood there before would switch it on again.
- **On, and off before anybody saw it**: the steering was off, as it should be, but for two seconds more every other order was refused.
- **A refusal told late.** "Turn left" with the steering off is refused at once, and was told after four seconds. Now one second after the program's words. Not so for "steering on": that has its whole two seconds, so that it never comes
  on after "it did not work".
- **Steering on, and no module**: the program engages without one. Now it tells at once, with "the steering is on", that nothing is heard of the module.
- **What the program refuses without a word.** It makes no turn of itself while contour is on, without a boundary of the field, or while it is turning already, and hides its buttons then. The orders went through, and "done" was told. Now they are refused with the reason, and the
  program's own words, when it has some, come before hers.
- **What goes off with it.** Contour or another line switches the automatic turns off. That is told with it. And *Undo* of "all sections on" gives back what was there before, section by section, when some of them had been switched by hand.

A curved line and circles round a pivot are shifted and undone as well. Not tried: a real tractor, a real module.

## Approaches

| Way | For | Against |
|---|---|---|
| The network that understands questions (`mind.bin`) learns the deeds, too | Free words | It is sure of a wrong thing now and then. For an answer that does no harm; for the steering it would |
| **The ways to ask are written down, and a sentence has to be one of them; one that only sounds like it is asked back (taken)** | What starts something can be read and tested, in every language; nothing to teach; 2 to 5 ms | Whoever says it quite differently gets the answer to a question instead |
| A large language model | Anything | Too big for a tablet, too slow, and it makes things up |

## Parts

| File | What |
|---|---|
| `knowledge/deeds/<language>.json` | For each deed the ways to say it, the question, and what is said when it is done; words that may be left out ("please"); yes and no; what is said when it did not work |
| `service/aoa/deeds.py` | `Deeds(lang words).heard(text) -> {"id", "cm", "sure"} | None` |
| `service/aoa/helper.py` | `find` and `hear` answer with `{"deed": {...}}` when it is one; `open` gives the menu |
| `ui/deeds.js` | Runs in the **program's** page: the only place that sends commands. `Deeds.make({send, tick, config, mine, said}).act(id, cm, until) -> Promise<{done, was, why, said}>` |
| `ui/ask.js`, `ui/ask.css` | The card, the way back, the menu, the new look |
| AgOpenOS | Puts `deeds.js` into the program's page and carries the message there and the answer back: [AGOPENOS.md](AGOPENOS.md) |

## The look

A picture of it was shown to the owner on 31 December. Agronika's sign are the rows of a field; they bend while somebody speaks. The big button to speak lies at the bottom, under the thumb. Above it a tile for
each thing that can be switched, with how it is *now*; a touch on it does the same as the word. The ready questions stay, one touch further.

The same day the owner asked for something "cooler, more modern, more like Agronika" in place of the question mark on the button. It is an A whose two sides are rows that run to the horizon, and between them the
bars of a voice. They move while it listens and while it speaks, and stand still otherwise. Straw is Agronika's own colour, blue is for what does something.

## What nobody has tried

The real program (only a made-up one did the deeds), a real cab, and people's own ways of saying it. No native speaker has read the ways to ask.
