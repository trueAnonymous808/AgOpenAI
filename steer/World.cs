using System.Globalization;
using System.Reflection;
using System.Text;
using System.Text.Json;
using AgOpenWeb.Models;

namespace Rig;

/// <summary>One case: the program set up as its owner would, the tractor driven along the passes, and what the page shows written down.</summary>
public sealed class World
{
    public const double Dt = 0.005;
    private const int StepsPerRow = 20;
    private const double Along = 30 * Math.PI / 180;       // the AB line's heading
    private const double LeadM = 12, BowM = 3;             // straight on by hand before AutoSteer goes on; the last of it in a bow, if the wheels are to stand over
    private const double TakenOverM = 3;                   // further off than this, the driver takes the wheel
    private const double EdgeM = 30;                       // the field's edge lies so far beyond the passes' ends
    private const double Settling = 10;                    // seconds of a pass that the figures leave out

    private readonly Case _case;
    private readonly Loop _loop = new();
    private readonly Guidance _guidance;
    private readonly Tractor _tractor;
    private readonly Receiver _receiver;
    private readonly Module _module;
    private readonly LocalPlane _plane = new(new Wgs84(50, 10), new SharedFieldProperties());
    private readonly Queue<byte[]> _answers = new();
    private readonly Queue<(long At, string Text)> _sentences = new();
    private readonly List<(long Step, string Kind, string Text)> _told = new();
    private readonly List<(double T, string Why)> _offByItself = new();
    private readonly List<(double T, string Why)> _takenOver = new();
    private readonly List<(int Pass, double SincePass, double Xte)> _held = new();
    private readonly List<string> _noEffect = new();
    private readonly StringBuilder _csv = new("t,engaged,xte,asked,actual,pwm,roll,imuHeading,gpsHeading,fixHeading,speed,fix,line,idle,trueXte,trueWheel,trueHeading,trueRoll,turning,trueAlong\n");
    private readonly int _stepsPerFix, _stepsPerLoop;

    private long _step, _zero = -1, _passStep;
    private int _pass;
    private bool _drives, _engaged, _handsOn = true, _turning;
    private List<Point> _path = new();
    private int _at;

    private readonly record struct Point(double E, double N, double Heading, double Curve);

    private bool Own => _case.Pass.Turns == "own";

    /// <summary>Seconds since AutoSteer first went on; -1 before.</summary>
    private double T => _zero < 0 ? -1 : (_step - _zero) * Dt;

    public World(Case c, string data)
    {
        _case = c;
        _stepsPerFix = Math.Max(1, (int)Math.Round(1 / (c.Gps.Hz * Dt)));
        _stepsPerLoop = Math.Max(1, (int)Math.Round(1 / (c.Motor.LoopHz * Dt)));
        _tractor = new Tractor(c, Along + Math.PI / 2);    // the ground falls to the right of the first pass
        _receiver = new Receiver(c);
        _module = new Module(c);
        _guidance = new Guidance(_loop, data, Own);
        _guidance.Told += Heard;
        _guidance.Udp.Sent += m => { if (_module.Take(m, T) is { } answer) _answers.Enqueue(answer); };
    }

    // The program's status line comes back to "1 module(s) active" after every other text, and repeats what it tells as a failure.
    private void Heard(string kind, string text)
    {
        text = OperatorText.English(text);
        if (kind == "status" && text.EndsWith("module(s) active", StringComparison.Ordinal)) return;
        if (kind == "failure" && _told.Count > 0 && _told[^1] is { Kind: "status" } last && last.Text == text) _told.RemoveAt(_told.Count - 1);
        _told.Add((_step, kind, text));
    }

    // ---- time ----

    private void Step()
    {
        if (_wall != null) KeepTime();
        _step++;
        double want = _drives ? _case.SpeedAt(Math.Max(0, T)) / 3.6 : 0;
        if (_handsOn) want = Math.Min(want, 8 / 3.6);
        _tractor.SpeedMs += Math.Clamp(want - _tractor.SpeedMs, -Dt, Dt);      // 1 m/s2
        _tractor.Step(T, _module.Pwm, _handsOn ? Hand() : double.NaN);
        if (_step % _stepsPerLoop == 0) _module.Loop(T, _case.Sensor.AtMotor ? _tractor.Motor : _tractor.Wheel);

        _loop.Advance(Dt);
        while (_answers.TryDequeue(out var answer)) _guidance.Udp.Bring(answer);
        _loop.Pump();
        if (_step % _stepsPerFix == 0)
            _sentences.Enqueue((_step + (long)Math.Round(_case.Gps.LatencyS / Dt), _receiver.Sentence(T, _loop.UtcNow, _tractor, Place)));
        while (_sentences.TryPeek(out var s) && s.At <= _step) _guidance.Fix(_sentences.Dequeue().Text);
        if (_step % 2 == 0) _guidance.Control();
        Watch();
        if (_zero >= 0 && _step % StepsPerRow == 0) Row();
        if (_wall != null && _zero >= 0) _took.Add(_wall.Elapsed.TotalMilliseconds - _begun);
    }

    // With RIG_CLOCK=1 it runs no faster than the clock, as on the machine, and tells how late the steps of 5 ms began and how long they took:
    // so it can be seen whether something else on the computer disturbs the steering.
    private readonly System.Diagnostics.Stopwatch? _wall = Environment.GetEnvironmentVariable("RIG_CLOCK") == "1" ? new() : null;
    private readonly List<double> _late = new(), _took = new();
    private double _begun;
    [System.Runtime.InteropServices.DllImport("winmm.dll")] private static extern uint timeBeginPeriod(uint ms);      // or a wait of 1 ms takes up to 16 there
    private void KeepTime()
    {
        if (_zero < 0) return;
        if (!_wall!.IsRunning) { if (OperatingSystem.IsWindows()) _ = timeBeginPeriod(1); _wall.Start(); }
        double due = (_step - _zero) * Dt * 1000;
        while (due - _wall.Elapsed.TotalMilliseconds is var left && left > 0) { if (left > 2) Thread.Sleep(1); else Thread.SpinWait(50); }
        _begun = _wall.Elapsed.TotalMilliseconds;
        _late.Add(_begun - due);
    }

    private object? Kept()
    {
        if (_late.Count == 0) return null;
        static double[] Of(List<double> all) { var s = all.Order().ToArray(); return new[] { 0.5, 0.99, 0.999, 1 }.Select(p => Math.Round(s[Math.Min(s.Length - 1, (int)(p * s.Length))], 2)).ToArray(); }
        return new { steps = _late.Count, what = "ms: half, 99 %, 99.9 %, all are below", late = Of(_late), took = Of(_took), over10 = _late.Count(l => l > 10), over50 = _late.Count(l => l > 50) };
    }

    private void Run(double seconds) { for (int i = 0; i < seconds / Dt; i++) Step(); }

    private bool Until(Func<bool> done, double seconds)
    {
        for (int i = 0; i < seconds / Dt && !done(); i++) { Step(); _guidance.SayYes(); }
        return done();
    }

    private (double Lat, double Lon) Place(double e, double n)
    {
        var p = _plane.ConvertGeoCoordToWgs84(new GeoCoord(n, e));
        return (p.Latitude, p.Longitude);
    }

    // ---- the driver ----

    private double HeadingOf(int pass) => Along + (pass % 2 == 0 ? 0 : Math.PI);
    // right of the pass's line in the way it is driven
    private double Aside(int pass)
    {
        double right = _tractor.E * Math.Cos(Along) - _tractor.N * Math.Sin(Along) - pass * _case.Pass.Width;
        return pass % 2 == 0 ? right : -right;
    }
    private double Forward(int pass) => _tractor.E * Math.Sin(HeadingOf(pass)) + _tractor.N * Math.Cos(HeadingOf(pass));

    // the angle that holds the path
    private double Hand()
    {
        if (_path.Count == 0) return 0;
        double Far(int i) => Math.Pow(_path[i].E - _tractor.E, 2) + Math.Pow(_path[i].N - _tractor.N, 2);
        while (_at + 1 < _path.Count && Far(_at + 1) <= Far(_at)) _at++;
        var p = _path[_at];
        double aside = (_tractor.E - p.E) * Math.Cos(p.Heading) - (_tractor.N - p.N) * Math.Sin(p.Heading);
        double askew = Math.IEEERemainder(_tractor.Heading - p.Heading, 2 * Math.PI);
        double ahead = _path[Math.Min(_path.Count - 1, _at + (int)(_tractor.SpeedMs * 0.15 / 0.1))].Curve;
        return Math.Atan(_case.Tractor.Wheelbase * (ahead - 0.16 * Math.Clamp(aside, -1.5, 1.5) - 0.8 * askew)) * 180 / Math.PI;
    }

    private void Follow(double e, double n, double heading, params (double Metres, double Curve)[] parts)
    {
        _path = [new Point(e, n, heading, parts[0].Curve)];
        _at = 0;
        foreach (var (metres, curve) in parts)
            for (int i = 0; i < metres / 0.1; i++)
            {
                double middle = heading + curve * 0.05;
                e += 0.1 * Math.Sin(middle);
                n += 0.1 * Math.Cos(middle);
                heading += curve * 0.1;
                _path.Add(new Point(e, n, heading, curve));
            }
    }

    // the last metres by hand, to where the case wants AutoSteer to go on: straight, and the last of them in the bow that the wheels stand in then
    private void Lead(int pass, double startForward, double metres)
    {
        var starts = _case.Pass.Starts;
        double[] start = starts[pass % starts.Length];
        double bow = start[2] == 0 ? 0 : Math.Min(BowM, metres), curve = Math.Tan(start[2] * Math.PI / 180) / _case.Tractor.Wheelbase;
        double across = pass * _case.Pass.Width + (pass % 2 == 0 ? start[0] : -start[0]), up = pass % 2 == 0 ? startForward : -startForward;
        double e = across * Math.Cos(Along) + up * Math.Sin(Along), n = -across * Math.Sin(Along) + up * Math.Cos(Along), askew = HeadingOf(pass) + start[1] * Math.PI / 180;
        for (int i = 0; i < Math.Round(bow / 0.1); i++)
        {
            e -= 0.1 * Math.Sin(askew - curve * 0.05);
            n -= 0.1 * Math.Cos(askew - curve * 0.05);
            askew -= curve * 0.1;
        }
        Follow(e - (metres - bow) * Math.Sin(askew), n - (metres - bow) * Math.Cos(askew), askew, (metres - bow, 0), (bow, curve));
    }

    // round to the next pass by hand: out a little to the other side, then round
    private void Turn(int pass)
    {
        double heading = HeadingOf(pass), across = pass * _case.Pass.Width, up = Forward(pass) * (pass % 2 == 0 ? 1 : -1);
        double tightest = 1.25 * _case.Tractor.Wheelbase / Math.Tan(_case.Tractor.MaxSteer * Math.PI / 180);
        double r = Math.Max(_case.Pass.Width / 2, tightest), way = pass % 2 == 0 ? 1 / r : -1 / r;
        double outward = Math.Acos(Math.Min(1, (_case.Pass.Width / (2 * r) + 1) / 2));
        Follow(across * Math.Cos(Along) + up * Math.Sin(Along), -across * Math.Sin(Along) + up * Math.Cos(Along), heading,
            (outward * r, -way), ((Math.PI + 2 * outward) * r, way), (outward * r, -way));
    }

    private bool PathDone => _at >= _path.Count - 2;

    private void TakeWheel(double metres)
    {
        _handsOn = true;
        double across = _pass * _case.Pass.Width, up = Forward(_pass) * (_pass % 2 == 0 ? 1 : -1);
        Follow(across * Math.Cos(Along) + up * Math.Sin(Along), -across * Math.Sin(Along) + up * Math.Cos(Along), HeadingOf(_pass), (Math.Max(1, metres), 0));
    }

    // AutoSteer went off by itself, or it goes where nobody would let it go
    private void Watch()
    {
        if (!_engaged) return;
        if (!_guidance.Vm.IsAutoSteerEngaged)
        {
            _engaged = false;
            _offByItself.Add((T, _told.LastOrDefault(m => m.Kind is "failure" or "status").Text ?? ""));
            TakeWheel(1000);
        }
        else if (!_turning && Math.Abs(Aside(_pass)) > TakenOverM)
        {
            _engaged = false;
            _takenOver.Add((T, FormattableString.Invariant($"{Aside(_pass):F1} m off the line")));
            _guidance.Send("autosteer.toggle");
            TakeWheel(1000);
        }
    }

    // ---- the case ----

    private static void Must(bool done, string what) { if (!done) throw new InvalidOperationException(what); }

    // The program drops a name that it does not know without a word: then the page shows the same as before.
    private void Set(string name, string value)
    {
        string Shown() => JsonSerializer.Serialize(_guidance.Page.BuildConfig(), Case.Json);
        string before = Shown();
        _guidance.Send("config.set", name + ":" + value);
        if (Shown() == before) _noEffect.Add(name + ":" + value);
    }

    private void SetUp()
    {
        var tr = _case.Tractor;
        FormattableString[] own =
        [
            $"vehicle.type:0", $"vehicle.wheelbase:{tr.Wheelbase}", $"vehicle.trackWidth:1.8",
            $"vehicle.antennaHeight:{tr.AntennaHeight}", $"vehicle.antennaPivot:{tr.AntennaPivot}", $"vehicle.antennaOffset:{tr.AntennaSide}",
            $"autosteer.maxSteerAngle:{tr.MaxSteer}", $"autosteer.countsPerDegree:100", $"autosteer.wasOffset:0",
            $"gps.isDualGps:{(_case.Imu.Kind == "dual" ? 1 : 0)}", $"gps.dualHeadingOffset:0", $"roll.rollZero:0", $"roll.isRollInvert:0",
            $"tool.type:rear", $"tool.numSections:1", $"tool.sectionWidth:0,{_case.Pass.Width * 100}", $"tool.offset:0", $"tool.overlap:0",
        ];
        foreach (var line in own) _guidance.Send("config.set", FormattableString.Invariant(line));
        foreach (var (name, value) in _case.Settings) Set(name, Case.Text(value));
        _guidance.Send("profile.save");
    }

    public string Drive(string csvFile, string jsonFile)
    {
        // standing where the first pass is come to
        Lead(0, 0, 25);
        (_tractor.E, _tractor.N, _tractor.Heading) = (_path[0].E, _path[0].N, _path[0].Heading);
        Run(1);
        SetUp();
        Run(3);
        var vm = _guidance.Vm;
        _guidance.Send("field.new", "rig");
        Must(Until(() => vm.IsFieldOpen && !vm.State.UI.IsBusy, 30), "the field did not open");
        _guidance.Send("field.startJob", "rig\tSpraying\trig\tSpraying rig");
        Until(() => false, 1);
        Must(Until(() => vm.IsFieldOpen && !vm.State.UI.IsBusy, 30), "the job did not start");
        // (the program's first pass is half a width beside the AB line, so that the line can be the field's edge)
        double half = _case.Pass.Width / 2, e = -half * Math.Cos(Along), n = half * Math.Sin(Along);
        var a = Place(e, n);
        var b = Place(e + 1000 * Math.Sin(Along), n + 1000 * Math.Cos(Along));
        _guidance.Send("track.latLonAB", FormattableString.Invariant($"{a.Lat:F9},{a.Lon:F9},{b.Lat:F9},{b.Lon:F9}"));
        if (!vm.IsAutoSteerAvailable) _guidance.Send("track.activate", "0");
        Must(Until(() => vm.IsAutoSteerAvailable, 5), "the AB line is not in use");
        if (Own) Edge();
        Run(1);
        var start = Settings();
        _drives = true;
        Until(() => PathDone && _step % StepsPerRow == 0, 60);
        _zero = _step;

        if (Own) OwnTurns();
        else for (_pass = 0; T < _case.Seconds; _pass++)
        {
            if (_pass > 0)
            {
                double end = Forward(_pass - 1);
                Until(() => PathDone || T >= _case.Seconds, 120);
                Lead(_pass, -end + LeadM, LeadM);
                Until(() => PathDone || T >= _case.Seconds, 60);
                if (T >= _case.Seconds) break;
            }
            double from = Forward(_pass);
            _passStep = _step;
            _guidance.Send("autosteer.toggle");
            _guidance.SayYes();
            _engaged = vm.IsAutoSteerEngaged;
            _handsOn = !_engaged;
            if (!_engaged) { _offByItself.Add((T, "did not go on: " + (_told.LastOrDefault().Text ?? ""))); TakeWheel(1000); }
            while (T < _case.Seconds && Forward(_pass) - from < _case.Pass.Length) Step();
            if (_engaged) { _engaged = false; _guidance.Send("autosteer.toggle"); }
            _handsOn = true;
            Turn(_pass);
        }
        Run(0.5);
        File.WriteAllText(csvFile, _csv.ToString());
        return Report(jsonFile, start);
    }

    // The field's edge round the passes, and the program's U-turns switched on. The first pass lies along the left side, so the first turn goes to the right.
    private void Edge()
    {
        var field = _guidance.Vm.State.Field.LocalPlane ?? throw new InvalidOperationException("the field has no place");
        double w = _case.Pass.Width, across = (Math.Ceiling(_case.Seconds * _case.SpeedAt(0) / 3.6 / _case.Pass.Length) + 4) * w;
        string Corner(double forward, double aside)
        {
            var p = Place(forward * Math.Sin(Along) + aside * Math.Cos(Along), forward * Math.Cos(Along) - aside * Math.Sin(Along));
            var g = field.ConvertWgs84ToGeoCoord(new Wgs84(p.Lat, p.Lon));
            return FormattableString.Invariant($"{g.Easting:F3},{g.Northing:F3}");
        }
        double from = -EdgeM, to = _case.Pass.Length + EdgeM;
        _guidance.Send("boundary.fromMapPoints", string.Join(';', Corner(from, -w / 2), Corner(to, -w / 2), Corner(to, across), Corner(from, across)));
        Must(Until(() => _guidance.Vm.State.Field.CurrentBoundary?.OuterBoundary != null, 10), "the field has no edge");
        if (!_guidance.Vm.IsYouTurnEnabled) _guidance.Send("youturn.toggle");
        Must(_guidance.Vm.IsYouTurnEnabled, "the U-turns did not go on");
    }

    // AutoSteer on from the first pass to the end; the program turns by itself. If it lets go on a pass, the driver holds the wheel for 3 seconds and tries again.
    private void OwnTurns()
    {
        _pass = 0;
        while (T < _case.Seconds)
        {
            _guidance.Send("autosteer.toggle");
            _guidance.SayYes();
            _engaged = _guidance.Vm.IsAutoSteerEngaged;
            _handsOn = !_engaged;
            _passStep = _step;
            if (!_engaged) { _offByItself.Add((T, "did not go on: " + (_told.LastOrDefault().Text ?? ""))); return; }
            while (T < _case.Seconds && _engaged)
            {
                Step();
                bool turning = _guidance.Vm.State.YouTurn.IsExecuting;
                if (_turning && !turning)
                {
                    _passStep = _step;
                    if (Math.Cos(_tractor.Heading - HeadingOf(_pass)) < 0) { _offByItself.Add((T, "a turn ended the wrong way round")); return; }
                }
                if (turning && !_turning) _pass += 1;
                _turning = turning;
            }
            if (_turning) return;
            Run(3);
        }
    }

    // ---- what is written down ----

    private static string N(double v, string format) => double.IsFinite(v) ? v.ToString(format, CultureInfo.InvariantCulture) : "";

    private void Row()
    {
        if (T > _case.Seconds) return;
        var tick = _guidance.Page.BuildTick(0);
        double aside = Aside(_pass), deg = 180 / Math.PI;
        if (_engaged && !_turning) _held.Add((_pass, (_step - _passStep) * Dt, aside));
        _csv.AppendJoin(',', N(T, "F1"), tick.IsAutoSteerEngaged && !_turning ? "1" : "0", tick.GuidanceActive ? N(tick.CrossTrackError, "F4") : "",
            N(tick.ChartSetSteer, "F2"), N(tick.ChartActualSteer, "F2"), N(tick.ChartPwm, "F0"), N(tick.Roll, "F2"),
            N(tick.ChartImuHeading, "F2"), N(tick.ChartGpsHeading, "F2"), N(tick.Pose.Heading * deg, "F2"), N(tick.Pose.Speed * 3.6, "F2"),
            tick.Fix.ToString(CultureInfo.InvariantCulture), (_pass + 1).ToString(CultureInfo.InvariantCulture), tick.IsAutoSteerEngaged && tick.ModuleNotSteering ? "1" : "0",
            N(aside, "F4"), N(_tractor.Wheel, "F3"), N(((_tractor.Heading * deg) % 360 + 360) % 360, "F3"), N(_tractor.RollDeg, "F3"), _turning ? "1" : "0",
            N(_tractor.E * Math.Sin(Along) + _tractor.N * Math.Cos(Along), "F2")).Append('\n');
    }

    private object Settings()
    {
        var c = _guidance.Page.BuildConfig();
        return new { autoSteer = c.AutoSteer, roll = c.Roll, module = _module.Settings };
    }

    private static (double? Rms, double? Mean, double? Most) Of(IReadOnlyCollection<double> xte) => xte.Count == 0 ? (null, null, null)
        : (Math.Round(Math.Sqrt(xte.Average(x => x * x)), 4), Math.Round(xte.Average(), 4), Math.Round(xte.Max(Math.Abs), 4));

    private string Report(string file, object start)
    {
        var used = _held.Where(h => h.SincePass >= Settling).ToList();
        var (rms, mean, most) = Of(used.Select(h => h.Xte).ToList());
        var auto = _guidance.Page.BuildConfig().AutoSteer;
        double At(long step) => Math.Round((step - _zero) * Dt, 1);
        var report = new
        {
            name = _case.Name,
            program = typeof(World).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion,
            trueXteRms = rms,
            trueXteMean = mean,
            trueXteMost = most,
            keptTime = Kept(),
            passes = _held.GroupBy(h => h.Pass).Select(g =>
            {
                var of = Of(g.Where(h => h.SincePass >= Settling).Select(h => h.Xte).ToList());
                return new { line = g.Key + 1, seconds = Math.Round(g.Max(h => h.SincePass), 1), rms = of.Rms, mean = of.Mean, most = of.Most };
            }),
            offByItself = _offByItself.Select(o => new { t = Math.Round(o.T, 1), why = o.Why }),
            takenOver = _takenOver.Select(o => new { t = Math.Round(o.T, 1), why = o.Why }),
            settingsWithoutEffect = _noEffect,
            tractorCheck = auto.TractorChecks.Split('\n', StringSplitOptions.RemoveEmptyEntries).Select(line =>
            {
                var p = line.Split('\t').Select(OperatorText.English).ToArray();
                return new { state = p[0], name = p.ElementAtOrDefault(1), detail = p.ElementAtOrDefault(2), advice = p.ElementAtOrDefault(3) };
            }),
            messages = _told.Select(m => new { t = At(m.Step), kind = m.Kind, text = m.Text }),
            settingsAtStart = start,
            settingsAtEnd = Settings(),
            @case = _case,
        };
        File.WriteAllText(file, JsonSerializer.Serialize(report, Case.Json) + "\n");
        string off = _offByItself.Count + _takenOver.Count == 0 ? "" : FormattableString.Invariant($", went off {_offByItself.Count} times, taken over {_takenOver.Count} times");
        if (_noEffect.Count > 0) off += ", changed nothing: " + string.Join(" ", _noEffect);
        int errors = _told.Count(m => m.Kind == "error");
        return FormattableString.Invariant($"{_case.Name,-22} rms {rms * 100,6:F1} cm  mean {mean * 100,6:F1} cm  most {most * 100,6:F1} cm{off}{(errors > 0 ? $", {errors} errors in the program" : "")}");
    }
}
