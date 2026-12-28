using System.Globalization;

namespace Rig;

/// <summary>Chance, the same for the same seed. Each part of the tractor has its own, so that a change in one leaves the others' as they were.</summary>
public sealed class Chance(int seed, int part)
{
    private readonly Random _random = new(unchecked(seed * 7919 + part * 104729));
    public double Even(double from, double to) => from + _random.NextDouble() * (to - from);
    public double Normal() => Math.Sqrt(-2 * Math.Log(1 - _random.NextDouble())) * Math.Cos(2 * Math.PI * _random.NextDouble());
    /// <summary>Whether something that comes so often a minute comes within this step.</summary>
    public bool Comes(double perMinute, double dt) => perMinute > 0 && _random.NextDouble() < perMinute / 60 * dt;
}

/// <summary>Noise that goes on from where it was (first order): spread 1, times what it is asked for.</summary>
public sealed class Wander(Chance chance, double seconds)
{
    private double _now = chance.Normal();
    public double Next(double dt)
    {
        double keep = Math.Exp(-dt / seconds);
        return _now = _now * keep + Math.Sqrt(1 - keep * keep) * chance.Normal();
    }
}

/// <summary>
/// The tractor on the ground: a bicycle at the rear axle. East and north in metres, headings clockwise from north, wheels and
/// roll to the right are plus.
/// </summary>
public sealed class Tractor
{
    private readonly Case _case;
    private readonly double _slopeTo;     // the way downhill, rad
    private readonly Queue<double> _pwm = new();
    private readonly Wander _push, _shake;
    private double _motorDegS;

    public double E, N, Heading, SpeedMs;
    /// <summary>The wheels, and the motor's side of the play.</summary>
    public double Wheel, Motor;
    public double RollDeg => _case.Ground.SlopeDeg * Math.Sin(_slopeTo - Heading);

    public Tractor(Case c, double downhill)
    {
        _case = c;
        _slopeTo = downhill;
        _push = new Wander(new Chance(c.Seed, 1), 2);
        _shake = new Wander(new Chance(c.Seed, 2), 0.5);
        for (int i = 0; i < (int)Math.Round(c.Motor.DeadS / World.Dt); i++) _pwm.Enqueue(0);
    }

    /// <param name="pwm">The motor's power, + turns the wheels to the left as in the firmware; NaN: off.</param>
    /// <param name="hand">The angle at which the driver holds the wheels; NaN: hands off.</param>
    public void Step(double t, double pwm, double hand)
    {
        const double dt = World.Dt;
        var m = _case.Motor;
        double max = _case.Tractor.MaxSteer;
        _pwm.Enqueue(double.IsNaN(pwm) ? 0 : pwm);
        double power = _pwm.Dequeue();
        if (!double.IsNaN(hand))
        {
            Wheel += Math.Clamp(Math.Clamp(hand, -max, max) - Wheel, -40 * dt, 40 * dt);
            Motor = Math.Clamp(Motor, Wheel - m.PlayDeg / 2, Wheel + m.PlayDeg / 2);
            _motorDegS = 0;
        }
        else
        {
            double degS = Math.Min(m.MaxDegS, m.DegSPerPwm * Math.Max(0, Math.Abs(power) - m.Friction)) * -Math.Sign(power);
            if (m.Inverted) degS = -degS;
            if (t >= m.DeadFrom) degS = 0;
            _motorDegS += (degS - _motorDegS) * (1 - Math.Exp(-dt / Math.Max(1e-6, m.LagS)));
            Motor = Math.Clamp(Motor + _motorDegS * dt, -max, max);
            // the ground turns the wheels about as far as the play lets it, 10 degrees a second for each degree a second of roughness
            double shaken = SpeedMs > 0.1 ? Wheel + 10 * _case.Ground.Rough * _shake.Next(dt) * dt : Wheel;
            Wheel = Math.Clamp(Math.Clamp(shaken, Motor - m.PlayDeg / 2, Motor + m.PlayDeg / 2), -max, max);
        }

        double rough = _push.Next(dt) * _case.Ground.Rough * Math.PI / 180;
        double turn = SpeedMs / _case.Tractor.Wheelbase * Math.Tan(Wheel * Math.PI / 180) + (SpeedMs > 0.1 ? rough : 0);
        double middle = Heading + turn * dt / 2;
        double aside = SpeedMs * Math.Tan(_case.Ground.SlipDeg * RollDeg * Math.PI / 180);
        E += (SpeedMs * Math.Sin(middle) + aside * Math.Cos(middle)) * dt;
        N += (SpeedMs * Math.Cos(middle) - aside * Math.Sin(middle)) * dt;
        Heading += turn * dt;
    }

    public (double E, double N) Antenna
    {
        get
        {
            var a = _case.Tractor;
            double side = a.AntennaSide + a.AntennaHeight * Math.Sin(RollDeg * Math.PI / 180), sin = Math.Sin(Heading), cos = Math.Cos(Heading);
            return (E + a.AntennaPivot * sin + side * cos, N + a.AntennaPivot * cos - side * sin);
        }
    }
}

/// <summary>The receiver and what tells the heading: one sentence a fix, as the module sends it.</summary>
public sealed class Receiver
{
    private readonly Case _case;
    private readonly Chance _white, _jump, _imu;
    private readonly Wander _wanderE, _wanderN;
    private readonly double _yawOffset;
    private double _jumpE, _jumpN, _jumpUntil;

    public Receiver(Case c)
    {
        _case = c;
        if (c.Imu.Kind is not ("imu" or "dual" or "none")) throw new InvalidDataException($"imu.kind '{c.Imu.Kind}': imu, dual or none");
        _white = new Chance(c.Seed, 3);
        _jump = new Chance(c.Seed, 4);
        _imu = new Chance(c.Seed, 5);
        var wander = new Chance(c.Seed, 6);
        _wanderE = new Wander(wander, 30);
        _wanderN = new Wander(wander, 30);
        _yawOffset = _imu.Even(0, 360);
    }

    public string Sentence(double t, DateTime utc, Tractor tractor, Func<double, double, (double Lat, double Lon)> place)
    {
        var g = _case.Gps;
        double dt = 1 / g.Hz;
        if (t > _jumpUntil) _jumpE = _jumpN = 0;
        if (t > _jumpUntil && _jump.Comes(g.JumpsPerMin, dt))
        {
            double way = _jump.Even(0, 2 * Math.PI);
            (_jumpE, _jumpN, _jumpUntil) = (g.JumpM * Math.Sin(way), g.JumpM * Math.Cos(way), t + _jump.Even(1, 5));
        }
        int fix = _case.FixAt(t);
        // without RTK the place wanders further: 20 times on float, 150 times on none
        double wander = g.WanderM * fix switch { 4 => 1, 5 => 20, _ => 150 };
        var (e, n) = tractor.Antenna;
        e += _jumpE + g.NoiseM * _white.Normal() + wander * _wanderE.Next(dt);
        n += _jumpN + g.NoiseM * _white.Normal() + wander * _wanderN.Next(dt);
        var (lat, lon) = place(e, n);
        double knots = Math.Max(0, tractor.SpeedMs + 0.01 * _white.Normal()) * 3.6 / 1.852;

        var i = _case.Imu;
        double roll = tractor.RollDeg + i.RollZeroDeg + i.NoiseDeg * _imu.Normal();
        if (i.RollInverted) roll = -roll;
        double heading = tractor.Heading * 180 / Math.PI + i.NoiseDeg * _imu.Normal();
        if (i.Kind == "imu") heading += _yawOffset + i.DriftDegMin * t / 60;
        heading = (heading % 360 + 360) % 360;
        string start = FormattableString.Invariant($",{utc:HHmmss.ff},{Degrees(lat, "00")},{(lat < 0 ? 'S' : 'N')},{Degrees(lon, "000")},{(lon < 0 ? 'W' : 'E')},{fix},20,0.7,100.00,1.0,{knots:F3},");
        string body = i.Kind switch
        {
            "dual" => FormattableString.Invariant($"PAOGI{start}{heading:F3},{roll:F3},0.00,0.00"),
            "imu" => FormattableString.Invariant($"PANDA{start}{(int)Math.Round(heading * 10) % 3600},{(int)Math.Round(roll * 10)},0,0"),
            _ => $"PANDA{start}65535,0,0,0",
        };
        int sum = 0;
        foreach (char c in body) sum ^= c;
        return $"${body}*{sum.ToString("X2", CultureInfo.InvariantCulture)}\r\n";
    }

    private static string Degrees(double v, string whole)
    {
        v = Math.Abs(v);
        int deg = (int)v;
        return deg.ToString(whole, CultureInfo.InvariantCulture) + ((v - deg) * 60).ToString("00.0000000", CultureInfo.InvariantCulture);
    }
}
