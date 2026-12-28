using AgOpenWeb.Models.Timing;
using AgOpenWeb.Services.Interfaces;

namespace Rig;

/// <summary>
/// The run's time and its one thread: the program's clock, its timers and its host loop. Time moves only by <see cref="Advance"/>,
/// and everything that is due runs then, in order, on the rig's own thread.
/// </summary>
public sealed class Loop : SynchronizationContext, IClock, IUiDispatcher, IUiTimerFactory
{
    private static readonly DateTime Start = new(2026, 6, 1, 8, 0, 0, DateTimeKind.Utc);
    private readonly int _thread = Environment.CurrentManagedThreadId;
    private readonly object _lock = new();
    private readonly Queue<Action> _posted = new();
    private readonly List<(long Due, long Order, TaskCompletionSource Over)> _waits = new();
    private readonly List<Timer> _timers = new();
    private long _ticks, _order;

    /// <summary>Something that the program ran on its host loop threw.</summary>
    public event Action<Exception>? Threw;

    public void Advance(double seconds)
    {
        _ticks += (long)Math.Round(seconds * 1e7);
        while (true)
        {
            TaskCompletionSource? over = null;
            lock (_lock)
            {
                int next = -1;
                for (int i = 0; i < _waits.Count; i++)
                    if (_waits[i].Due <= _ticks && (next < 0 || (_waits[i].Due, _waits[i].Order).CompareTo((_waits[next].Due, _waits[next].Order)) < 0)) next = i;
                if (next >= 0) { over = _waits[next].Over; _waits.RemoveAt(next); }
            }
            if (over == null) break;
            Guarded(() => over.TrySetResult());
        }
        Pump();
        foreach (var timer in _timers.ToArray())
            if (timer.IsEnabled && timer.Due <= _ticks) { Guarded(timer.Fire); Pump(); }
    }

    /// <summary>Runs what was posted, and what that posts.</summary>
    public void Pump()
    {
        while (true)
        {
            Action? work;
            lock (_lock) if (!_posted.TryDequeue(out work)) return;
            Guarded(work);
        }
    }

    private void Guarded(Action work)
    {
        try { work(); }
        catch (Exception ex) { Threw?.Invoke(ex); }
    }

    // ---- the program's clock ----
    public DateTime UtcNow => Start.AddTicks(Interlocked.Read(ref _ticks));
    public DateTime Now => DateTime.SpecifyKind(UtcNow, DateTimeKind.Local);
    // (0 stands for "never" in places of the program)
    public long GetTimestamp() => Interlocked.Read(ref _ticks) + 1_000_000_000;
    public long Frequency => 10_000_000;
    public double ElapsedSeconds(long from, long to) => (to - from) / 1e7;
    public double ElapsedMs(long from, long to) => (to - from) / 1e4;
    public double TimeScale { get; set; } = 1;
    public Task Delay(int ms, CancellationToken stop)
    {
        var over = new TaskCompletionSource();
        lock (_lock) _waits.Add((_ticks + ms * 10_000L, _order++, over));
        return stop.CanBeCanceled ? over.Task.WaitAsync(stop) : over.Task;
    }

    // ---- its host loop ----
    public bool CheckAccess() => Environment.CurrentManagedThreadId == _thread;
    public void Post(Action action, UiDispatcherPriority priority = UiDispatcherPriority.Default) { lock (_lock) _posted.Enqueue(action); }
    public Task InvokeAsync(Action action, UiDispatcherPriority priority = UiDispatcherPriority.Default)
    {
        var done = new TaskCompletionSource();
        Post(() =>
        {
            try { action(); done.SetResult(); }
            catch (Exception ex) { done.SetException(ex); }
        });
        return done.Task;
    }
    public override void Post(SendOrPostCallback d, object? state) => Post(() => d(state));
    public override SynchronizationContext CreateCopy() => this;

    // ---- its timers ----
    public IUiTimer Create()
    {
        var timer = new Timer(this);
        _timers.Add(timer);
        return timer;
    }

    private sealed class Timer(Loop loop) : IUiTimer
    {
        private TimeSpan _interval;
        public long Due;
        public TimeSpan Interval { get => _interval; set { _interval = value; Due = loop._ticks + value.Ticks; } }
        public bool IsEnabled { get; private set; }
        public event EventHandler? Tick;
        public void Start() { IsEnabled = true; Due = loop._ticks + _interval.Ticks; }
        public void Stop() => IsEnabled = false;
        public void Fire()
        {
            Due = Math.Max(Due + _interval.Ticks, loop._ticks + 1);
            Tick?.Invoke(this, EventArgs.Empty);
        }
    }
}
