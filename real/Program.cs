// The guidance program itself, for the trial of the orders: its own start, its own page, its own simulator, in one process.
// Nothing of it reaches a real module or the network: IUdpCommunicationService is one in memory, with a steering module that answers as the AiO board does;
// no corrections, no serial port, no road map; and the page is served to this computer only (real/take.sh).
//
//   real <folder>        its data goes to that folder. It says "ready" and the address, then takes one line after the other and answers each with one line:
//   <command>|<value>    a command of the page, as another screen would send it
//   = speed 8            the simulated tractor's speed, km/h
//   = sim                the simulator on, and it moves the steering: as at the start
//   = switch 1           the module's steer switch: 1 is off
//   = module 0           the module says nothing any more
//   = how                how it is in the program, not in the page: JSON
using System.Collections.Concurrent;
using System.Globalization;
using System.Net;
using System.Reflection;
using System.Text.Json;
using AgOpenWeb.Models;
using AgOpenWeb.Models.Ntrip;
using AgOpenWeb.Models.State;
using AgOpenWeb.RemoteServer;
using AgOpenWeb.RemoteWiring;
using AgOpenWeb.Services;
using AgOpenWeb.Services.Interfaces;
using AgOpenWeb.Services.Network;
using AgOpenWeb.ViewModels;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
var answers = Console.Out;
Console.SetOut(TextWriter.Null);         // the program writes there, too
var folder = Path.GetFullPath(args[0]);
Directory.CreateDirectory(folder);
Environment.SetEnvironmentVariable(AppDataRoot.EnvVar, folder);

var told = new ConcurrentQueue<string>();
var udp = new MemoryUdp();
var s = new ServiceCollection();
s.AddLogging(b => { b.SetMinimumLevel(LogLevel.Error); b.AddProvider(new Errors(text => told.Enqueue("error: " + text))); });
s.AddBackendServices();
s.RemoveAll<AgOpenWeb.Services.Navigation.RoadNavigationService>();
s.RemoveAll<AgOpenWeb.Services.Logging.DriveRecorder>();
s.AddSingleton<IUdpCommunicationService>(udp);
s.AddSingleton<INtripClientService, NoCorrections>();
s.AddSingleton<INetworkWatcher, NoNetwork>();
s.AddSingleton<ILocalNetworkInfoProvider, NoNetwork>();
s.AddSingleton<IBatteryService, AgOpenWeb.Services.Battery.NullBatteryService>();
s.AddSingleton(new AgOpenWeb.Services.Configurator.HostSerialPorts(() => [], _ => false));
var sp = s.BuildServiceProvider();

var program = await WebBackend.StartAsync(sp, new NoPictures());
var vm = program.ViewModel;
var page = sp.GetRequiredService<IUiDispatcher>();
await page.InvokeAsync(() => { });
vm.FailureReported += text => told.Enqueue("failure: " + text);
var state = sp.GetRequiredService<ApplicationState>();
await page.InvokeAsync(() => { vm.IsSimulatorEnabled = true; vm.IsSimulatorDrivingSteering = true; });
answers.WriteLine($"ready http://127.0.0.1:{program.Server.Port}/");

for (string? line; (line = Console.ReadLine()) != null;)
{
    try
    {
        var answer = "ok";
        if (line == "= how") await page.InvokeAsync(() => answer = JsonSerializer.Serialize(new
        {
            steer = vm.IsAutoSteerEngaged, able = vm.IsAutoSteerAvailable, idle = state.Connections.IsModuleNotSteering, master = vm.IsSectionMasterOn, manual = vm.IsManualSectionMode, contour = vm.IsContourModeOn,
            field = vm.IsFieldOpen ? vm.CurrentFieldName : "", simulator = vm.IsSimulatorEnabled, driving = vm.IsSimulatorDrivingSteering, speed = vm.SimulatorSpeedKph, prompt = vm.IsPromptPending ? vm.ConfirmationDialogMessage ?? vm.ErrorDialogMessage : null,
            status = udp.Status, told = Drain(),
        }));
        else if (line.StartsWith("= speed ")) await page.InvokeAsync(() => vm.SimulatorSpeedKph = double.Parse(line[8..], CultureInfo.InvariantCulture));
        else if (line == "= sim") await page.InvokeAsync(() => { vm.IsSimulatorEnabled = true; vm.IsSimulatorDrivingSteering = true; });
        else if (line.StartsWith("= switch ")) udp.Switch = line[9..] == "1" ? 1 : 0;
        else if (line.StartsWith("= module ")) udp.Answers = line[9..] == "1";
        else
        {
            var cut = line.IndexOf('|');
            program.Server.CommandHandler!(cut < 0 ? line : line[..cut], cut < 0 ? "" : line[(cut + 1)..]);
            await Task.Delay(60);
            await page.InvokeAsync(() => { });
        }
        answers.WriteLine(answer);
    }
    catch (Exception e) { answers.WriteLine("failed: " + e.Message.ReplaceLineEndings(" ")); }
}
Environment.Exit(0);

string[] Drain() { var all = new List<string>(); while (told.TryDequeue(out var t)) all.Add(t.ReplaceLineEndings(" ")); return [.. all]; }

/// <summary>The network in memory, and in it a steering module: wheels that follow the angle at once.</summary>
sealed class MemoryUdp : IUdpCommunicationService
{
    private DateTime _heard = DateTime.MinValue;
    public volatile int Switch, Status;
    public volatile bool Answers = true;

    public event EventHandler<UdpDataReceivedEventArgs>? DataReceived;
    public event EventHandler<ModuleConnectionEventArgs>? ModuleConnectionChanged { add { } remove { } }

    public void SendToModules(byte[] d)
    {
        if (!Answers || d.Length < 10 || d[3] != 254) return;
        Status = d[7];
        Bring([0x80, 0x81, 0x7E, 253, 8, d[8], d[9], 9999 & 255, 9999 >> 8, 8888 & 255, 8888 >> 8, (byte)(4 | Switch << 1 | 1), 0, 0]);
    }

    public void SendHelloPacket() { if (Answers) Bring([0x80, 0x81, 126, 126, 5, 0, 0, 0, 0, (byte)(4 | Switch << 1 | 1), 0]); }

    private void Bring(byte[] m)
    {
        int sum = 0;
        for (int i = 2; i < m.Length - 1; i++) sum += m[i];
        m[^1] = (byte)sum;
        _heard = DateTime.UtcNow;
        // not in the thread that sends: the real answer comes from the network, too
        ThreadPool.QueueUserWorkItem(_ => DataReceived?.Invoke(this, new UdpDataReceivedEventArgs { Data = m, PGN = m[3], RemoteEndPoint = new IPEndPoint(IPAddress.Loopback, 0), Timestamp = DateTime.Now }));
    }

    public bool IsModuleHelloOk(ModuleType module) => IsModuleDataOk(module);
    public bool IsModuleDataOk(ModuleType module) => module == ModuleType.AutoSteer && (DateTime.UtcNow - _heard).TotalSeconds < 1.5;
    public bool IsConnected => true;
    public string? LocalIPAddress => null;
    public IReadOnlyList<string> GetLocalIpAddresses() => [];
    public Task StartAsync() => Task.CompletedTask;
    public Task StopAsync() => Task.CompletedTask;
    public void SendToLoopback(byte[] data) { }
    public void SendGpsDataToLoopback(byte[] data) { }
    public string? GetModuleIpAddress(ModuleType module) => null;
    public string? GetModuleSubnet() => null;
    public string? GetScanReplySubnet() => null;
    public string? GetActiveModuleSubnet() => null;
    public IPAddress? GetGpsSourceAddress(double maxAgeSeconds = 10) => null;
    public void ScanModules() { }
    public void SetModuleSubnet(byte octet1, byte octet2, byte octet3) { }
}

sealed class NoNetwork : INetworkWatcher, ILocalNetworkInfoProvider
{
    public void Subscribe(NetworkStage stage, Action<NetworkCheckReason> onCheck) { }
    public void NotifyChanged() { }
    public IReadOnlyList<LocalNetworkAddress> GetIPv4Addresses() => [];
}

sealed class NoPictures : IBoundaryImageryCapture
{
    public Task<bool> TryCaptureAsync(double mercMinX, double mercMaxX, double mercMinY, double mercMaxY, string outPath) => Task.FromResult(false);
}

sealed class NoCorrections : INtripClientService
{
    public event EventHandler<NtripConnectionEventArgs>? ConnectionStatusChanged { add { } remove { } }
    public event EventHandler<RtcmDataReceivedEventArgs>? RtcmDataReceived { add { } remove { } }
    public event EventHandler<NtripNoticeEventArgs>? Notice { add { } remove { } }
    public NtripService Using => NtripService.Main;
    public bool HasFallback => false;
    public bool MainIsBack => false;
    public Task SwitchToAsync(NtripService service) => Task.CompletedTask;
    public bool IsConnected => false;
    public bool IsActive => false;
    public NtripSessionStatus Status => NtripSessionStatus.Idle;
    public NtripServiceInfo? Service => null;
    public IReadOnlyList<NtripEvent> Events => [];
    public ulong TotalBytesReceived => 0;
    public (string Address, bool Unicast) RtcmDestination => ("", false);
    public RtcmStreamSnapshot GetRtcmStreamSnapshot() => new(0, 0, 0, false, 0, []);
    public Task ConnectAsync(NtripConfiguration config) => Task.CompletedTask;
    public Task DisconnectAsync() => Task.CompletedTask;
    public Task SendGgaSentenceAsync(string ggaSentence) => Task.CompletedTask;
}

sealed class Errors(Action<string> tell) : ILoggerProvider, ILogger
{
    public ILogger CreateLogger(string categoryName) => this;
    public IDisposable? BeginScope<TState>(TState state) where TState : notnull => null;
    public bool IsEnabled(LogLevel level) => level >= LogLevel.Error;
    public void Log<TState>(LogLevel level, EventId id, TState state, Exception? ex, Func<TState, Exception?, string> text)
    {
        if (IsEnabled(level)) tell(text(state, ex) + (ex == null ? "" : " " + ex));
    }
    public void Dispose() { }
}
