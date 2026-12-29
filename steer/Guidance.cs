using System.Net;
using System.Reflection;
using System.Text;
using AgOpenWeb.Models.Configuration;
using AgOpenWeb.Models.GPS;
using AgOpenWeb.Models.State;
using AgOpenWeb.Models.Timing;
using AgOpenWeb.RemoteServer;
using AgOpenWeb.RemoteWiring;
using AgOpenWeb.Services;
using AgOpenWeb.Services.Interfaces;
using AgOpenWeb.Services.Network;
using AgOpenWeb.Services.Pipeline;
using AgOpenWeb.Services.YouTurn;
using AgOpenWeb.Services.YouTurn.Planner;
using AgOpenWeb.ViewModels;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;

namespace Rig;

/// <summary>
/// The guidance program, all of it its own services, started as it starts itself (WebBackend.StartAsync) but for the web server,
/// the serial ports and the task controller. What would open a socket is replaced by one in memory.
/// </summary>
public sealed class Guidance
{
    private readonly Loop _loop;
    private readonly RemoteServerHost _server = new();     // never started: it only takes the page's command handler
    private readonly Action<string, string> _command;
    private readonly IAutoSteerService _steer;
    private readonly ManualSteerMachineLoop _control;
    private readonly ServiceProvider _services;
    private readonly TurnPlannerService? _planner;

    public MainViewModel Vm { get; }
    public SceneProjector Page { get; }
    public MemoryUdp Udp { get; } = new();

    /// <summary>What the program tells the driver, and what went wrong in it: kind and text.</summary>
    public event Action<string, string>? Told;

    /// <param name="folder">The run's own data folder: settings, profiles, fields.</param>
    /// <param name="turns">It drives its U-turns, too.</param>
    public Guidance(Loop loop, string folder, bool turns = false)
    {
        _loop = loop;
        Environment.SetEnvironmentVariable(AppDataRoot.EnvVar, folder);
        Clock.Set(loop);
        SynchronizationContext.SetSynchronizationContext(loop);
        loop.Threw += ex => Told?.Invoke("error", ex.ToString());

        var s = new ServiceCollection();
        s.AddLogging(b => { b.SetMinimumLevel(LogLevel.Error); b.AddProvider(new Errors(text => Told?.Invoke("error", text))); });
        s.AddBackendServices();
        // no recorder and no road map: they have threads and connections of their own
        s.RemoveAll<TurnPlannerService>();
        // The search for turns not on its own thread but step by step with the fixes, as slowly as on the weakest computer that the program is made for (AgOpenWeb's PlannerClock).
        const double posesPerFix = SearchOptions.PiPosesPerSecond * 0.1;
        if (turns) s.AddSingleton(p => new TurnPlannerService(p.GetRequiredService<ILogger<TurnPlannerService>>(), inline: true)
        { FixesToAnswer = a => a is TurnAnswer t ? Math.Max(1, (int)Math.Ceiling(t.Report.Poses / posesPerFix)) : 1, FillPosesPerFix = posesPerFix });
        s.RemoveAll<AgOpenWeb.Services.Logging.DriveRecorder>();
        s.RemoveAll<AgOpenWeb.Services.Navigation.RoadNavigationService>();
        s.AddSingleton<IUdpCommunicationService>(Udp);
        s.AddSingleton<INtripClientService, NoCorrections>();
        s.AddSingleton<INetworkWatcher, NoNetwork>();
        s.AddSingleton<ILocalNetworkInfoProvider, NoNetwork>();
        s.AddSingleton<IBatteryService, AgOpenWeb.Services.Battery.NullBatteryService>();
        s.AddSingleton<IUiDispatcher>(loop);
        s.AddSingleton<IUiTimerFactory>(loop);
        s.AddSingleton<ManualSteerMachineLoop>(_ => new ManualSteerMachineLoop(100));
        s.AddSingleton<ISteerMachineLoopService>(p => p.GetRequiredService<ManualSteerMachineLoop>());
        var sp = _services = s.BuildServiceProvider();

        sp.GetRequiredService<SettingRefusalReporter>();
        sp.GetRequiredService<ISettingsService>().Load();
        var config = sp.GetRequiredService<IConfigurationService>();
        config.LoadAppSettings();
        sp.GetRequiredService<IPersistentStateService>().Load();
        WebBackend.WireCrossServices(sp);
        ((GpsPipelineService)sp.GetRequiredService<IGpsPipelineService>()).SynchronousMode = true;   // each fix through at once, on this thread
        Vm = WebBackend.CreateViewModel(sp);
        RemoteServerWiring.Wire(_server, Vm, sp, config, new NoPictures());
        _command = (Action<string, string>)typeof(RemoteServerHost).GetField("_commandHandler", BindingFlags.NonPublic | BindingFlags.Instance)!.GetValue(_server)!;

        _steer = sp.GetRequiredService<IAutoSteerService>();
        _planner = sp.GetService<TurnPlannerService>();
        _control = sp.GetRequiredService<ManualSteerMachineLoop>();
        var fusion = sp.GetRequiredService<IGpsHeadingFusionService>();
        Page = new SceneProjector(sp.GetRequiredService<ApplicationState>(), sp.GetRequiredService<ISectionControlService>(), sp.GetRequiredService<IToolPositionService>(),
            sp.GetRequiredService<ConfigurationStore>(), sp.GetRequiredService<ICoverageMapService>(), sp.GetRequiredService<IJobService>(), config, _steer,
            sp.GetRequiredService<ISmartWasCalibrationService>(), Udp, sp.GetRequiredService<INtripProfileService>(), sp.GetRequiredService<IFieldService>(),
            sp.GetRequiredService<ISettingsService>(), sp.GetRequiredService<IVehicleProfileService>(), sp.GetRequiredService<IPersistentStateService>())
        { HeadingChartProvider = () => (fusion.GpsHeadingDeg, fusion.ImuCorrectedDeg) };

        Vm.FailureReported += text => Told?.Invoke("failure", text);
        string? status = null;
        Vm.PropertyChanged += (_, e) =>
        {
            if (e.PropertyName != nameof(MainViewModel.StatusMessage) || Vm.StatusMessage is not { Length: > 0 } text || text == status) return;
            Told?.Invoke("status", status = text);
        };
        Vm.IsSimulatorEnabled = false;
        loop.Pump();
    }

    /// <summary>A command of the page, as a browser sends it.</summary>
    public void Send(string command, string arg = "")
    {
        _command(command, arg);
        _loop.Pump();
    }

    public void Fix(string sentence)
    {
        _planner?.NextFix();
        _steer.ProcessGpsDatagram(Encoding.ASCII.GetBytes(sentence), GpsSource.ModulePort);
        _loop.Pump();
    }

    /// <summary>One round of the 100 Hz loop, which sends PGN 254.</summary>
    public void Control()
    {
        _control.Tick(_loop.GetTimestamp());
        _loop.Pump();
    }

    /// <summary>The questions that a driver would answer with yes.</summary>
    public void SayYes()
    {
        if (!Vm.IsPromptPending) return;
        Told?.Invoke("question", $"{Vm.ConfirmationDialogTitle ?? Vm.ErrorDialogTitle}: {Vm.ConfirmationDialogMessage ?? Vm.ErrorDialogMessage}");
        Send("prompt.answer", FormattableString.Invariant($"{Vm.PromptSeq},1,0"));
    }

    // ---- stand-ins: nothing here opens a socket ----

    private sealed class NoNetwork : INetworkWatcher, ILocalNetworkInfoProvider
    {
        public void Subscribe(NetworkStage stage, Action<NetworkCheckReason> onCheck) { }
        public void NotifyChanged() { }
        public IReadOnlyList<LocalNetworkAddress> GetIPv4Addresses() => [];
    }

    private sealed class NoPictures : IBoundaryImageryCapture
    {
        public Task<bool> TryCaptureAsync(double mercMinX, double mercMaxX, double mercMinY, double mercMaxY, string outPath) => Task.FromResult(false);
    }

    private sealed class NoCorrections : INtripClientService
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

    private sealed class Errors(Action<string> tell) : ILoggerProvider, ILogger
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
}

/// <summary>The network in memory: the modules' messages go to whoever listens to <see cref="Sent"/>, and theirs come in by <see cref="Bring"/>.</summary>
public sealed class MemoryUdp : IUdpCommunicationService
{
    private DateTime _data = DateTime.MinValue, _hello = DateTime.MinValue;

    public event EventHandler<UdpDataReceivedEventArgs>? DataReceived;
    public event EventHandler<ModuleConnectionEventArgs>? ModuleConnectionChanged { add { } remove { } }
    public event Action<byte[]>? Sent;

    public void Bring(byte[] message)
    {
        if (message[3] == 126) _hello = Clock.Current.UtcNow; else _data = Clock.Current.UtcNow;
        DataReceived?.Invoke(this, new UdpDataReceivedEventArgs { Data = message, PGN = message[3], RemoteEndPoint = new IPEndPoint(IPAddress.Loopback, 0), Timestamp = Clock.Current.Now });
    }

    public void SendToModules(byte[] data) => Sent?.Invoke((byte[])data.Clone());   // (the program writes its next message into the same array)
    public void SendHelloPacket() => Sent?.Invoke([0x80, 0x81, 0x7F, 200, 3, 56, 0, 0, 0x47]);

    public bool IsModuleHelloOk(ModuleType module) => module == ModuleType.AutoSteer && (Clock.Current.UtcNow - _hello).TotalSeconds < 3;
    public bool IsModuleDataOk(ModuleType module) => module == ModuleType.AutoSteer && (Clock.Current.UtcNow - _data).TotalSeconds < 1.5;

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
