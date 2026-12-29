# The texts of the fault finder and the adviser, in every language

`knowledge/why/<lang>.json` got 45 new keys, from `drove` to `advise-none`, and `knowledge/panel/<lang>.json` five: `set`, `set-back`, `set-did`, `set-better`, `set-worse`. English is the original, Hungarian
shows how free a translation may be. The helper tells the farmer with them what it found out from the way the tractor drove, what to do about it, and which settings it would try.

- `is-…` says what is wrong, `do-…` what to do about it. They stand one after the other; `is-…` also stands alone in a list of what is possible.
- Say it as you would to a farmer in the cab: short sentences, plain words, no jargon. Not word for word. Use the words for steering, wheels, sensor, line, roll that the same file and
  `knowledge/lang/<lang>.json` already use, and address the farmer the same way (du/Sie, te/ön ...) as they do.
- Marks such as `{app:Gain / PWM}` stay exactly as they are, in English: the program puts the name in that stands on the screen in that language. Every mark of the English text must be there, once,
  and no other. Set them in the quotation marks that the other texts of the file use, if they use any. Case endings do not go onto a mark: build the sentence so that the name can stand unchanged.
- `{to}` and `{from}` become a length such as "4 cm" or "2 in". Both must be there where the English has them. They, too, take no ending.
- "AutoSteer", "RTK", "GPS", "IMU": as the other texts of the file have them.
- Keep the order of the keys and the look of the file: one space before each line, UTF-8, a last `}` without an empty line. Change none of the older keys.

## What was measured with a tape

`knowledge/why/<lang>.json`: the keys from `tape` to `lean-sure`; `knowledge/panel/<lang>.json`: those from `tape` to `tape-steers`. The same rules hold, and these:

- The driver has driven three passes side by side, stands in the middle one, looks the way it was driven, and measures the joint on each side: is it wider or narrower than it should be? A pass is one drive
  across the field; the joint is where two of them meet. Use the words that the entries `pass-gap`, `overlap` and `tool-offset` in `knowledge/lang/<lang>.json` use for pass, joint, implement and offset.
- `tape-wider` and `tape-narrower` stand on two small buttons beside a number, `tape-left` and `tape-right` of the panel before it ("On the left: 12 cm wider"): one word or two.
- `{off}`, `{from}` and `{to}` become lengths such as "4 cm"; the `{to}` of `tape-width` becomes "Overlap 4 cm" or "Gap 4 cm" in that language. `{n}` becomes 1, 2 or 3.
- "Counts the roll the wrong way round": when the tractor leans to the left, the program believes that it leans to the right.
- `lean-left` and `lean-right` of the panel stand on two buttons: the driver says which side of the tractor is lower.
