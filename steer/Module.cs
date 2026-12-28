namespace Rig;

/// <summary>
/// The steering module as the AiO v4 firmware does it (Autosteer.ino, AutosteerPID.ino, AogSteerSafety.h): the sensor's counts,
/// the settings of PGN 252 and 251, the motor's power and the switch that is let go when the program stops steering.
/// </summary>
public sealed class Module(Case c)
{
    private const int Middle = 6805;             // the sensor's counts at 2.5 V
    private const double SensorCounts = 100;     // counts of this tractor's sensor for one degree
    private readonly Chance _noise = new(c.Seed, 7), _jumps = new(c.Seed, 8);
    private int _kp = 120, _high = 160, _low = 36, _min = 30, _offset, _badReads, _sinceOff;
    private double _counts = 100, _ackermann = 1, _asked, _kmh, _validAt = -10, _jumpUntil, _jump;
    private bool _invertSensor, _invertMotor, _on, _onChanged;
    private int? _stuckAt;

    public double AngleDeg { get; private set; }
    /// <summary>+ turns the wheels to the left; NaN: the motor is off.</summary>
    public double Pwm { get; private set; } = double.NaN;
    /// <summary>1: the module does not steer (as the firmware's steerSwitch).</summary>
    public int Switch { get; private set; } = 1;
    public object Settings => new { kp = _kp, highPwm = _high, lowPwm = _low, minPwm = _min, counts = _counts, zero = _offset, ackermann = _ackermann, invertSensor = _invertSensor, invertMotor = _invertMotor };

    /// <summary>A message of the program; the answer, if there is one.</summary>
    public byte[]? Take(byte[] d, double t)
    {
        if (d.Length < 6 || d[0] != 0x80 || d[1] != 0x81 || d[2] != 0x7F) return null;
        switch (d[3])
        {
            case 254 when d.Length >= 14:
                _kmh = (d[5] | d[6] << 8) * 0.1;
                bool on = (d[7] & 1) != 0;
                _onChanged |= on != _on;
                _on = on;
                _asked = (short)(d[8] | d[9] << 8) * 0.01;
                if (_on && Switch == 0) _validAt = t;
                int angle = (short)(AngleDeg * 100), pwm = double.IsNaN(Pwm) ? 0 : (int)Math.Abs(Pwm);
                // no IMU on the module (9999, 8888); the work and the remote switch are not wired and read 1
                return Close([0x80, 0x81, 0x7E, 253, 8, (byte)angle, (byte)(angle >> 8), 9999 & 255, 9999 >> 8, 8888 & 255, 8888 >> 8, (byte)(4 | Switch << 1 | 1), (byte)pwm, 0]);
            case 252 when d.Length >= 14:
                _kp = d[5];
                _high = d[6];
                _min = d[8];
                _low = (byte)(_min * 1.2);       // the firmware takes this, not the program's own low PWM
                _counts = d[9];
                _offset = (short)(d[10] | d[11] << 8);
                _ackermann = d[12] * 0.01;
                return null;
            case 251 when d.Length >= 9:
                _invertSensor = (d[5] & 1) != 0;
                _invertMotor = (d[5] & 4) != 0;
                return null;
            case 200:
                int a = (short)(AngleDeg * 100), raw = (short)_raw;
                return Close([0x80, 0x81, 126, 126, 5, (byte)a, (byte)(a >> 8), (byte)raw, (byte)(raw >> 8), (byte)(4 | Switch << 1 | 1), 0]);
        }
        return null;
    }

    private static byte[] Close(byte[] m)
    {
        int sum = 0;
        for (int i = 2; i < m.Length - 1; i++) sum += m[i];
        m[^1] = (byte)sum;
        return m;
    }

    private int _raw = Middle;

    private int Read(double t, double wheel)
    {
        var s = c.Sensor;
        if (t >= s.StuckFrom) return _stuckAt ??= _raw;
        if (t > _jumpUntil) _jump = 0;
        if (t > _jumpUntil && _jumps.Comes(s.JumpsPerMin, 1 / c.Motor.LoopHz))   // a bad contact: off for a moment
        {
            _jump = _jumps.Even(0, 1) < 0.5 ? -s.JumpDeg : s.JumpDeg;
            _jumpUntil = t + _jumps.Even(0.05, 0.3);
        }
        double deg = (wheel + s.ZeroDeg) * s.Scale * (s.Inverted ? -1 : 1) + _jump + s.NoiseDeg * _noise.Normal();
        return Math.Clamp((int)Math.Round(Middle + deg * SensorCounts), 0, 2 * Middle);
    }

    /// <summary>One round of the firmware's loop.</summary>
    public void Loop(double t, double wheel)
    {
        if (_onChanged && _on) Switch = 0;
        _onChanged = false;
        if (Switch == 0 && !_on) { if (++_sinceOff > 30) { Switch = 1; _sinceOff = 0; } }
        else _sinceOff = 0;

        _raw = Read(t, wheel);
        bool bad = _raw < 20 || _raw > 14000;
        _badReads = bad ? _badReads + 1 : 0;
        if (!bad)
        {
            double angle = _invertSensor ? (_raw - Middle - _offset) / -_counts : (_raw - Middle + _offset) / _counts;
            AngleDeg = angle < 0 ? angle * _ackermann : angle;
        }
        if (_badReads >= 3 || Math.Abs(AngleDeg) > 50 || _kmh > 25) Switch = 1;

        if (!_on || Switch == 1 || t - _validAt > 0.75) { Pwm = double.NaN; return; }
        double error = AngleDeg - _asked;
        if (_kmh < 0.2) error = 0;
        int pwm = (int)(_kp * error);
        int most = Math.Abs(error) < 3 ? (int)(Math.Abs(error) * ((_high - _low) / 3.0) + _low) : _high;
        pwm = Math.Clamp(pwm + Math.Sign(pwm) * _min, -most, most);
        Pwm = _invertMotor ? -pwm : pwm;
    }
}
