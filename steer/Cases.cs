using System.Globalization;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Rig;

/// <summary>One case of the list: an invented tractor, its faults and the settings. The defaults are a sound tractor.</summary>
public sealed record Case
{
    public string Name { get; init; } = "sound";
    public int Seed { get; init; } = 1;
    public double Seconds { get; init; } = 240;
    /// <summary>km/h, or a list of [t, km/h] with straight lines between.</summary>
    public JsonElement? SpeedKmh { get; init; }
    public TractorSpec Tractor { get; init; } = new();
    public MotorSpec Motor { get; init; } = new();
    public SensorSpec Sensor { get; init; } = new();
    public GpsSpec Gps { get; init; } = new();
    public ImuSpec Imu { get; init; } = new();
    public GroundSpec Ground { get; init; } = new();
    public PassSpec Pass { get; init; } = new();
    /// <summary>config.set names with their values.</summary>
    public Dictionary<string, JsonElement> Settings { get; init; } = new();

    public double SpeedAt(double t) => Of(SpeedKmh, t, 8, between: true);
    public int FixAt(double t) => (int)Of(Gps.Fix, t, 4, between: false);

    public static readonly JsonSerializerOptions Json = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        PropertyNameCaseInsensitive = true,
        ReadCommentHandling = JsonCommentHandling.Skip,
        AllowTrailingCommas = true,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,   // a name typed wrong is told, not left out
        NumberHandling = JsonNumberHandling.AllowNamedFloatingPointLiterals,
        Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        WriteIndented = true,
    };

    public static List<Case> Read(string file)
    {
        var cases = JsonSerializer.Deserialize<List<Case>>(File.ReadAllText(file), Json) ?? new();
        var twice = cases.GroupBy(c => c.Name, StringComparer.OrdinalIgnoreCase).FirstOrDefault(g => g.Count() > 1);
        if (twice != null) throw new InvalidDataException($"two cases are named {twice.Key}");
        if (cases.FirstOrDefault(c => c.Name.Length == 0 || c.Name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0) is { } bad)
            throw new InvalidDataException($"'{bad.Name}' cannot be a file's name");
        return cases;
    }

    // a number, or a list of [t, value]
    private static double Of(JsonElement? of, double t, double otherwise, bool between)
    {
        if (of is not { } e || e.ValueKind == JsonValueKind.Null) return otherwise;
        if (e.ValueKind == JsonValueKind.Number) return e.GetDouble();
        double value = double.NaN, before = 0;
        foreach (var point in e.EnumerateArray())
        {
            double at = point[0].GetDouble(), v = point[1].GetDouble();
            if (double.IsNaN(value) || at <= t) { value = v; before = at; continue; }
            return between ? value + (v - value) * (t - before) / (at - before) : value;
        }
        return double.IsNaN(value) ? otherwise : value;
    }

    /// <summary>A setting's value as the page sends it.</summary>
    public static string Text(JsonElement value) => value.ValueKind switch
    {
        JsonValueKind.True => "1",
        JsonValueKind.False => "0",
        JsonValueKind.String => value.GetString()!,
        JsonValueKind.Number => value.GetDouble().ToString(CultureInfo.InvariantCulture),
        _ => value.GetRawText(),
    };
}

public sealed record TractorSpec
{
    public double Wheelbase { get; init; } = 2.8;
    public double MaxSteer { get; init; } = 38;
    public double AntennaPivot { get; init; } = 0.8;
    public double AntennaHeight { get; init; } = 3.0;
    public double AntennaSide { get; init; }
}

public sealed record MotorSpec
{
    /// <summary>25 degrees a second at full power (255). With 0.25 the program's usual gain of 50 makes the wheels hunt, see RIG.md.</summary>
    public double DegSPerPwm { get; init; } = 0.1;
    public double Friction { get; init; } = 12;
    public double MaxDegS { get; init; } = 30;
    public double LagS { get; init; } = 0.05;
    public double DeadS { get; init; } = 0.08;
    public double PlayDeg { get; init; } = 0.3;
    public bool Inverted { get; init; }
    public double? DeadFrom { get; init; }
    /// <summary>How often the module works out the motor's power: 40 times a second in the firmware (LOOP_TIME 25 ms).</summary>
    public double LoopHz { get; init; } = 40;
}

public sealed record SensorSpec
{
    public double ZeroDeg { get; init; }
    public double Scale { get; init; } = 1;
    public double NoiseDeg { get; init; } = 0.05;
    public double JumpsPerMin { get; init; }
    public double JumpDeg { get; init; }
    public double? StuckFrom { get; init; }
    public bool Inverted { get; init; }
    /// <summary>The sensor sits on the motor's side of the play: what the wheels do inside it, nobody measures.</summary>
    public bool AtMotor { get; init; }
}

public sealed record GpsSpec
{
    public double Hz { get; init; } = 10;
    public double NoiseM { get; init; } = 0.005;
    public double WanderM { get; init; } = 0.008;
    public double JumpsPerMin { get; init; }
    public double JumpM { get; init; }
    public double LatencyS { get; init; } = 0.05;
    /// <summary>4 RTK, 5 float, 1 none; or a list of [t, fix].</summary>
    public JsonElement? Fix { get; init; }
}

public sealed record ImuSpec
{
    public string Kind { get; init; } = "imu";
    public double NoiseDeg { get; init; } = 0.05;
    public double DriftDegMin { get; init; }
    public double RollZeroDeg { get; init; }
    public bool RollInverted { get; init; }
}

public sealed record GroundSpec
{
    public double SlopeDeg { get; init; }
    public double SlipDeg { get; init; } = 0.1;
    public double Rough { get; init; } = 0.3;
}

public sealed record PassSpec
{
    public double Length { get; init; } = 250;
    public double Width { get; init; } = 6;
    /// <summary>"hand": the driver turns, AutoSteer off. "own": the program's own U-turns, in a field with an edge; the length is then the field's.</summary>
    public string Turns { get; init; } = "hand";
    /// <summary>How the tractor stands when AutoSteer goes on after a turn by hand, one after the other: [metres right of the line, degrees askew to the right, degrees that the wheels stand over to the right].</summary>
    public double[][] Starts { get; init; } = [[0.3, 2, 0]];
}
