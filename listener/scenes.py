"""Makes up what the microphone could hear, many scenes at once on the graphics card: a voice, what goes before and after it, the cab, the radio."""
import numpy as np
import torch
from sound import BANDS, EPS, FRAME, GAIN, BIAS, HOP, RATE, ROOT, SLOW, bands

LONG = int(3.2 * RATE)
WIDER = np.linspace(0.84, 1.19, 15)         # other people have a shorter or longer throat


class Clips:
    """Many clips as one long row of numbers, taken from by number."""
    def __init__(self, clips, device):
        self.long = torch.tensor([len(c) for c in clips], device=device)
        self.at = torch.cat([torch.zeros(1, dtype=torch.long, device=device), self.long.cumsum(0)[:-1]])
        self.all = torch.empty(int(self.long.sum()) + 1, dtype=torch.int16, device=device)
        for i in range(0, len(clips), 200):         # not all of it twice in the machine's own memory
            some = torch.from_numpy(np.concatenate(clips[i:i + 200]))
            self.all[int(self.at[i]):int(self.at[i]) + len(some)] = some.to(device)
        self.all[-1] = 0

    def take(self, which, begin, speed, n=LONG):
        """(scenes, n): the clip `which` of each scene, begun `begin` samples before the scene (later, if that is below zero), played `speed` times as fast.
        Silence where it has not begun or is over."""
        where = (torch.arange(n, device=self.all.device)[None] * speed[:, None] + begin[:, None])
        low = where.floor().long()
        part, end = (where - low), self.long[which][:, None]
        look = lambda k: torch.where((k >= 0) & (k < end), self.all[(self.at[which][:, None] + k).clamp(0, len(self.all) - 1)].float(), 0.0)
        return (look(low) * (1 - part) + look(low + 1) * part) / 32768


def level(x):
    """Loudness of the speech itself, for each scene."""
    parts = x[:, :x.shape[1] // 320 * 320].reshape(len(x), -1, 320).square().mean(2)
    spoken = parts > parts.amax(1, keepdim=True) / 300
    return ((parts * spoken).sum(1) / spoken.sum(1).clamp(min=1)).sqrt()


class Scenes:
    def __init__(self, seed, voices, others, noises, device="cuda"):
        """voices: {voice: {kind: [(clip, speaker, text)]}}, others: [clip], noises: (many, samples)"""
        self.r, self.g, self.on = np.random.default_rng(seed), torch.Generator(device), device
        self.g.manual_seed(seed)
        self.other = Clips(others, device)
        share = self.other.long.double()
        self.share = share / share.sum()
        self.noises = torch.from_numpy(np.asarray(noises, np.float32)).to(device).half()
        clips, self.of, self.weight, self.same = [], {k: [] for k in ("name", "alike", "talk")}, {k: [] for k in ("name", "alike", "talk")}, {}
        for v, kinds in voices.items():
            # A voice of many speakers counts as many, but not as much as each of them alone would.
            much = len({c[1] for c in kinds["name"]}) ** 0.5
            for kind, some in kinds.items():
                for clip, who, _ in some:
                    if kind == "talk":
                        self.same.setdefault((v, who), []).append(len(clips))
                    self.of[kind].append((len(clips), v, who))
                    self.weight[kind].append(much / len(some))
                    clips.append(np.asarray(clip))
        self.clips = Clips(clips, device)
        self.weight = {k: np.array(w) / sum(w) for k, w in self.weight.items()}
        self.long = self.clips.long.cpu().numpy()
        self.hard = []

    def u(self, low, high, n):
        return self.r.uniform(low, high, n)

    def talk(self, n):
        """(which clip of other people, where in it)"""
        which = torch.multinomial(self.share, n, replacement=True, generator=self.g)
        return which, (torch.rand(n, device=self.on, generator=self.g) * (self.other.long[which] - LONG).clamp(min=1)).floor()

    def batch(self, n):
        """(sound, the last sample of the name or 0, whether somebody speaks at each number of the network)"""
        r, on = self.r, self.on
        t = lambda a: torch.as_tensor(np.asarray(a), device=on, dtype=torch.float32)
        kind = r.choice(["name", "alike", "talk", "people", "hard", "nothing"], n, p=[0.40, 0.17, 0.06, 0.15, 0.11, 0.11])
        made, one = np.isin(kind, ["name", "alike", "talk"]), torch.ones(n, device=on)
        # The made voices: which clip, how fast, where it ends.
        pick = np.zeros(n, int)
        after = np.zeros(n, int)
        has = np.zeros(n, bool)
        for k in ("name", "alike", "talk"):
            here = np.flatnonzero(kind == k)
            for i, j in zip(here, r.choice(len(self.of[k]), len(here), p=self.weight[k])):
                pick[i], v, who = self.of[k][j]
                if (some := self.same.get((v, who))) and r.random() < 0.6:
                    after[i], has[i] = r.choice(some), True
        speed = np.where(r.random(n) < 0.7, self.u(0.8, 1.25, n), 1.0)          # higher and lower: as if somebody else had said it
        end = np.where(made, self.u(1.35, 2.85, n) * RATE, 0).astype(int)
        begin = np.where(made, end - self.long[pick] / speed, 0)
        x = self.clips.take(torch.as_tensor(pick, device=on), t(-begin * speed), t(speed)) * t(made)[:, None]
        loud_clip = level(x)
        # The question behind it, by the same speaker.
        gap = self.u(0, 0.7, n) ** 1.5 * RATE
        x += self.clips.take(torch.as_tensor(after, device=on), t(-(end + gap) * speed), t(speed)) * t(made & has)[:, None]
        # Something said before, by somebody else.
        gap = self.u(0.05, 0.6, n) * RATE
        which, at = self.talk(n)
        before = self.other.take(which, at, one) * (torch.arange(LONG, device=on)[None] < t(begin - gap)[:, None])
        some = made & (r.random(n) < 0.4) & (begin > gap + 1600)
        x += before * (t(self.u(0.2, 1, n)) * loud_clip / level(before).clamp(min=1e-3) * t(some))[:, None]
        # Other people, and the places in what they say that sounded like the name before.
        which, at = self.talk(n)
        if self.hard:
            for i in np.flatnonzero(kind == "hard"):
                which[i], a = self.hard[r.integers(len(self.hard))]
                at[i] = max(0, a - int(r.uniform(1.6, 3) * RATE))
        x += self.other.take(which, at, one) * t(np.isin(kind, ["people", "hard"]))[:, None]
        silent = torch.as_tensor(kind == "nothing", device=on)
        loud = torch.where(torch.as_tensor(made, device=on), loud_clip, level(x))
        power = torch.nn.functional.avg_pool1d(x.square()[:, None], FRAME, 2 * HOP)
        spoken = (power.sqrt() > (loud * 0.12)[:, None, None]).float()
        spoken = (torch.nn.functional.max_pool1d(spoken, 5, 1, 2)[:, 0] > 0) & ~silent[:, None]           # the short stops within a word are no silence
        # The room.
        there = r.random(n) < 0.85
        roomy = self.room(x, n)
        x = torch.where(torch.as_tensor(there, device=on)[:, None], roomy * (loud / level(roomy).clamp(min=1e-4))[:, None], x)
        # The cab.
        where = torch.as_tensor(r.integers(0, self.noises.shape[1] - LONG, n), device=on)[:, None] + torch.arange(LONG, device=on)[None]
        cab = self.noises[torch.as_tensor(r.integers(0, len(self.noises), n), device=on)[:, None], where].float()
        x = x + cab * (loud / 10 ** (t(self.u(-3, 28, n)) / 20) * t(r.random(n) < 0.82))[:, None]
        which, at = self.talk(n)                            # the radio, or somebody on the phone
        radio = self.other.take(which, at, one)
        x = x + radio * (loud / level(radio).clamp(min=1e-3) / 10 ** (t(self.u(3, 20, n)) / 20) * t(r.random(n) < 0.2))[:, None]
        x = x * (10 ** (t(self.u(-38, -8, n)) / 20) / loud.clamp(min=1e-4))[:, None]
        x = torch.where(t(r.random(n))[:, None] < 0.1, (x * 3).clamp(-0.9, 0.9), x)
        hiss = torch.randn(n, LONG, device=on, generator=self.g) * (10 ** (t(self.u(-90, -40, n)) / 20))[:, None]
        still = cab * (t(r.random(n) < 0.7) * 10 ** (t(self.u(-50, -8, n)) / 20))[:, None] + hiss
        x = torch.where(silent[:, None], (still * 32768).round() / 32768, x)
        return x, torch.as_tensor(np.where(kind == "name", end, 0), device=on), spoken

    def room(self, x, n):
        """How a small cab, and a microphone somewhere in it, changes a voice."""
        long = torch.as_tensor(self.u(0.03, 0.22, n) * RATE, device=self.on, dtype=torch.float32)[:, None]
        k = torch.arange(4096, device=self.on)[None]
        hall = torch.randn(n, 4096, device=self.on, generator=self.g) * torch.exp(-k / long * 6.9) * (k < long) * torch.as_tensor(self.u(0.05, 0.5, n), device=self.on, dtype=torch.float32)[:, None]
        hall[:, 0] = 1
        size = LONG + 4096
        f = np.fft.rfftfreq(size, 1 / RATE)
        points = np.array([0, 150, 400, 1000, 2500, 5000, 8000])
        r = self.r
        tone = np.stack([r.uniform(-25, 0, n), r.uniform(-12, 3, n), *r.normal(0, 4, (4, n)), r.uniform(-20, 5, n)], 1)
        if not hasattr(self, "between"):
            self.between = torch.as_tensor(np.stack([np.interp(f, points, np.eye(7)[i]) for i in range(7)]), device=self.on, dtype=torch.float32)
        tone = 10 ** ((torch.as_tensor(tone, device=self.on, dtype=torch.float32) @ self.between) / 20)
        return torch.fft.irfft(torch.fft.rfft(x, size) * torch.fft.rfft(hall, size) * tone, size)[:, :LONG]


class Ears(torch.nn.Module):
    """What Ear in sound.py gives, for many scenes at once. warp: for each scene which of WIDER; then a few bands or moments may be hidden, too."""
    def __init__(self):
        super().__init__()
        self.register_buffer("window", torch.hann_window(FRAME))
        self.register_buffer("bands", torch.from_numpy(np.stack([bands(w) for w in [1.0, *WIDER]])))
        far = 420
        self.register_buffer("fall", (SLOW * (1 - SLOW) ** torch.arange(far, dtype=torch.float32)).flip(0)[None, None])

    def forward(self, x, warp=None):
        power = torch.fft.rfft(x.unfold(-1, FRAME, HOP) * self.window).abs().square()
        e = power @ (self.bands[0].T if warp is None else self.bands[warp].transpose(1, 2))
        e = e.transpose(1, 2).reshape(len(x) * BANDS, 1, -1)
        far = self.fall.shape[2]
        # The slow average as a sum over the past; before the beginning it was always as in the first frame.
        slow = torch.nn.functional.conv1d(torch.cat([e[:, :, :1].expand(-1, -1, far - 1), e], 2), self.fall) + (1 - SLOW) ** far * e[:, :, :1]
        return ((e / (EPS + slow) ** GAIN + BIAS) ** ROOT - BIAS ** ROOT).reshape(len(x), BANDS, -1)
