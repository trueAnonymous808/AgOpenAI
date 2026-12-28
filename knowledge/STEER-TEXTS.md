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
