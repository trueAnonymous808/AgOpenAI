using System.Diagnostics;
using System.Globalization;
using Rig;

// rig <cases.json> <folder> [--only name] [--jobs n]
// One case runs in this process; several run each in a process of its own (the program keeps its state in statics), n at a time.
string? only = null;
int jobs = 2;
var names = new List<string>();
for (int i = 0; i < args.Length; i++)
{
    if (args[i] == "--only" && i + 1 < args.Length) only = args[++i];
    else if (args[i] == "--jobs" && i + 1 < args.Length && int.TryParse(args[i + 1], CultureInfo.InvariantCulture, out int n)) { jobs = Math.Clamp(n, 1, 16); i++; }
    else names.Add(args[i]);
}
if (names.Count != 2 || names.Any(a => a.StartsWith('-')))
{
    Console.Error.WriteLine("rig <cases.json> <folder> [--only name] [--jobs n]");
    return 2;
}

var say = Console.Out;
Console.SetOut(TextWriter.Null);     // the program's own lines
var clock = Stopwatch.StartNew();
string folder = Path.GetFullPath(names[1]);
List<Case> cases;
try { cases = Case.Read(names[0]); }
catch (Exception ex) when (ex is System.Text.Json.JsonException or IOException or InvalidDataException) { Console.Error.WriteLine($"{names[0]}: {ex.Message}"); return 2; }
if (only != null) cases = cases.Where(c => c.Name == only).ToList();
if (cases.Count == 0) { Console.Error.WriteLine(only == null ? "no cases" : $"no case is named {only}"); return 2; }
Directory.CreateDirectory(folder);

if (cases.Count == 1) return RunHere(cases[0]);

int failed = 0;
Parallel.ForEach(cases, new ParallelOptions { MaxDegreeOfParallelism = jobs }, c => { if (!RunBeside(c)) Interlocked.Increment(ref failed); });
say.WriteLine(FormattableString.Invariant($"{cases.Count} cases in {clock.Elapsed.TotalSeconds:F0} s{(failed > 0 ? $", {failed} failed" : "")}"));
return failed > 0 ? 1 : 0;

int RunHere(Case c)
{
    // the program's settings, profiles and fields of this run; gone afterwards
    string data = Path.Combine(Path.GetTempPath(), "steer-rig", $"{Environment.ProcessId}-{c.Name}");
    Directory.CreateDirectory(data);
    int code = 0;
    try
    {
        string line = new World(c, data).Drive(Path.Combine(folder, c.Name + ".csv"), Path.Combine(folder, c.Name + ".json"));
        say.WriteLine(FormattableString.Invariant($"{line}  ({clock.Elapsed.TotalSeconds:F1} s)"));
    }
    catch (Exception ex)
    {
        say.WriteLine($"{c.Name,-22} FAILED: {ex}");
        code = 1;
    }
    try { Directory.Delete(data, recursive: true); }
    catch (IOException) { }      // a file still being written; it is in the temporary folder
    catch (UnauthorizedAccessException) { }
    Environment.Exit(code);      // the program has threads of its own that wait for nothing
    return code;
}

bool RunBeside(Case c)
{
    string own = Environment.ProcessPath!, dll = typeof(Case).Assembly.Location;
    var start = new ProcessStartInfo(own) { UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true };
    if (!Path.GetFileNameWithoutExtension(own).Equals("rig", StringComparison.OrdinalIgnoreCase)) start.ArgumentList.Add(dll);   // started as "dotnet rig.dll"
    foreach (string a in new[] { names[0], folder, "--only", c.Name }) start.ArgumentList.Add(a);
    using var run = Process.Start(start)!;
    say.Write(run.StandardOutput.ReadToEnd());
    run.WaitForExit();
    return run.ExitCode == 0;
}
