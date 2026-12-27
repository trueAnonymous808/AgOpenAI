# The part on the internet

`cloud/worker.js` turns a recording into text. It runs at Cloudflare, on the free plan, on the owner's account; farmers need no account.
It keeps and logs nothing that was said.

**Why at all?** A tablet with a newer processor can hear by itself, in five languages so far; that way comes first, and needs neither this nor internet. This part is for
weak tablets and for the languages that the small recogniser does not know or does not hear well enough, such as Turkish and Romanian. Everything else, finding the answer too,
is done on the machine.

## Putting it there

Once, by the owner of the account, with [Node](https://nodejs.org) on the computer:

1. Make a free account at Cloudflare. Stay on the free plan: it refuses when the day's share is used up, and never bills.
2. In `cloud/`: `npx wrangler deploy`. It asks to sign in, and at the end shows an address like `https://agopenai.<name>.workers.dev`.
3. That address goes into AgOpenOS ([AGOPENOS.md](AGOPENOS.md), "Asking by voice"). It is no secret.

## Limits

20 recordings a day for a machine, 60 for an internet address, 1,200 for everybody. By Cloudflare's price list (read on 27 December 2026) a minute of speech
costs 46.63 of the 10,000 free neurons a day: 1,200 recordings of 6 seconds are about 5,600, and of 15 seconds about 14,000. So on a day of long questions the free
share can end first, and the panel says that it is used up. The counts are kept as salted hashes and wiped at midnight UTC.

## Not tried yet

It has never run at Cloudflare. Its code was run here with stand-ins for the model and the storage. To see first, once the account is there:

- whether their model takes the browser's WebM/Opus recordings (their documentation does not say);
- how good and how quick it is, against whisper.cpp with the same model ([TRIAL.md](TRIAL.md));
- whether the free plan's 10 ms of processor time are enough.
