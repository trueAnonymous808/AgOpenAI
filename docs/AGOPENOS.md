# How AgOpenOS includes it

For the first stage: ready questions, typed questions, "Why does it not steer?". No internet, no speech. A proposal, read from AgOpenOS f499217 and
AgOpenWeb's page; nothing of it is built in or tried on a terminal yet.

## What goes where

| From here | On the terminal |
|---|---|
| `service/aoa/` | `/usr/lib/aow/aoa/` |
| `knowledge/` without anything else | `/usr/share/aow/aoa/` |
| `ui/ask.js`, `ui/ask.css` | `/usr/share/aow/ui/` (served as `/ui/ask.js`, `/ui/ask.css` like the others) |

Python's own library is enough. AgOpenOS names one commit of this repository in its build, as it does for AgOpenWeb.

The names of buttons come from the installed programs, so an answer never names a button the driver does not see:

- AgOpenOS's own: `i18n.js` and `lang-*.json` in `/usr/share/aow/ui`.
- AgOpenWeb's: its texts are **inside** the program file, not on the disk. So `build/publish-app.sh` must copy them out, in the same step that builds the program:
  `cp -r "$www/i18n" "$out/i18n"`. They then change together with the program, and go back with it, too. `en.json` must be among them.

## The service

systemd holds the socket and starts the service at the first question, so the start of the machine costs nothing. `aow-ask.socket`:

```ini
[Unit]
Description=AgOpenAI, the helper: its socket

[Socket]
ListenStream=/run/aow-ask/ask.sock
SocketGroup=aowsys
SocketMode=0660

[Install]
WantedBy=sockets.target
```

`aow-ask.service`, with a user of its own that may do nothing else:

```ini
[Unit]
Description=AgOpenAI, the helper
After=agopenweb.service
PartOf=agopenweb.service
StartLimitIntervalSec=0

[Service]
ExecStart=/bin/sh -c 'dir=$(cat /run/aow/app-dir 2>/dev/null); [ -d "$dir/i18n" ] || dir=/opt/agopenweb; exec /usr/bin/python3 -m aoa.serve /run/aow-ask/ask.sock /usr/share/aow/aoa /usr/share/aow/ui "$dir/i18n"'
WorkingDirectory=/usr/lib/aow
DynamicUser=true
CPUWeight=20
Nice=10
MemoryMax=128M
OOMScoreAdjust=500
PrivateNetwork=true
RestrictAddressFamilies=AF_UNIX
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
NoNewPrivileges=true
InaccessiblePaths=-/data
```

`PartOf`: another version of the program means other names, so it ends with the old one, and the next question starts it again. `After`: not before the new version is chosen. It has no network and does not see `/data`: it can send nothing and read no field.
It writes no question down. When it stops, only the "?" stops; the guidance does not need it, and it has the smallest share of the processor.

## The server

`server.py` passes a request on, as `together()` does:

```python
ASK = "/run/aow-ask/ask.sock"

def ask(req):
    """The helper (AgOpenAI): it answers from ready texts."""
    if req.get("do") not in ("open", "find", "answer"):
        raise BadRequest("bad-request")
    ...            # connect, one line of JSON there, one line back, 3 s at most
```

and `"/api/ask": ask` in `POST`. The answers are below 64 KB; `{"error": ...}` comes back when it can not answer.

## The page

`index.html`: the style sheet, `<script src="/ui/ask.js"></script>` before `app.js`, and the button after `<div class="grow"></div>`:

```html
<button type="button" id="st-ask" class="st">?</button>
```

`app.js`, once:

```js
const helper = AgOpenAI.mount({
  box: document.querySelector('main'), button: $('st-ask'),
  call: r => api('ask', r), lang: () => lang, rtl: () => RTL.includes(lang),
  state: () => ({ app: !!told, ...told }),
  page: name => name === 'program' ? showProgram() : openSystem(name),     // whatever these are called there
});
```

`helper.close()` when the machine is locked, and while the installer runs there is no button. The panel lies at the left in every language: at the right it would cover the
button that switches AutoSteer off. Its own keyboard (`#aoa-keys`) is used in place of the page's, which has only a to z: the field must not open `osk`, too.

The program goes on being drawn beside the panel: opening it must **not** count as "covered".

## What the program's page has to tell

`build/agopenweb-aow-language.js` sends `ready()` every two seconds. "Why does it not steer?" needs five more of its values; they all exist in the page:

| Name | From |
|---|---|
| `operator` | `iHoldControl` |
| `steer` | `tick.op.autoSteer` |
| `idle` | `tick.op.autoSteer && tick.op.moduleNotSteering` |
| `line` | `tick.op.autoSteerAvail` |
| `said`, `ago` | the last message of the host (`hostText`) that `/^(AutoSteer (off:|disengaged (-|for)|not available -|is off)|Guidance stopped|Steer module stopped)/` fits; seconds since then. Any other message must not take its place, and both are forgotten when AutoSteer comes on |

`msg` is the English text, before `hostText()` puts it into the driver's language. It stays inside the terminal: page, server, service, and is not kept. Messages can name
a field or a line; the filter lets only those about steering through, and the service looks for fixed parts of them and never gives them back.
`publish-app.sh` should check that these names are still there, as it does for the others.

## To try before it is given to anyone

1. The page of a terminal in a virtual machine: open, type, touch, "Show me", all with the simulator on, 1280 × 800 and 800 × 1280, Hungarian, Urdu, Chinese.
2. Each reason once: no line, another screen in control, module pulled out, too fast, RTK lost.
3. `systemctl stop aow-ask.socket aow-ask.service`: the panel says that it does not answer, everything else goes on.
4. The load of the processor with the panel open, and the guidance loop's worst gap, with and without.
5. An update of the program and going back: the names in the answers follow.
