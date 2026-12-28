// Not part of the rig's own program: take.sh puts this file into the copy of AgOpenWeb.Models, so that what asked the
// computer for the time asks the clock that the rig sets (Clock.Set).
#nullable enable
using System;
using System.Threading;
using System.Threading.Tasks;
using AgOpenWeb.Models.Timing;

/// <summary>Stopwatch, TickCount64 and DateTime.Now by the program's exchangeable clock.</summary>
public static class RunWatch
{
    public static long Frequency => Clock.Current.Frequency;
    public static long Ms => Clock.Current.GetTimestamp() / (Clock.Current.Frequency / 1000);
    public static DateTime Now => Clock.Current.Now;
    public static DateTime UtcNow => Clock.Current.UtcNow;
    public static long GetTimestamp() => Clock.Current.GetTimestamp();
    public static TimeSpan GetElapsedTime(long from) => GetElapsedTime(from, GetTimestamp());
    public static TimeSpan GetElapsedTime(long from, long to) => TimeSpan.FromSeconds((to - from) / (double)Frequency);

    public static Task Delay(int ms) => Clock.Current.Delay(ms, CancellationToken.None);
    public static Task Delay(int ms, CancellationToken stop) => Clock.Current.Delay(ms, stop);

    /// <summary>Task.Run without the other thread: done when it returns.</summary>
    public static Task Run(Action work)
    {
        try { work(); return Task.CompletedTask; }
        catch (Exception ex) { return Task.FromException(ex); }
    }

    public static Task<T> Run<T>(Func<T> work)
    {
        try { return Task.FromResult(work()); }
        catch (Exception ex) { return Task.FromException<T>(ex); }
    }

    public static Task Run(Func<Task> work) => work();
}

/// <summary>System.Threading.Timer by the same clock.</summary>
public sealed class RunTimer : IDisposable
{
    private readonly TimerCallback _call;
    private readonly object? _state;
    private int _turn;

    public RunTimer(TimerCallback callback, object? state, int dueTime, int period)
    {
        _call = callback;
        _state = state;
        Change(dueTime, period);
    }

    public bool Change(int dueTime, int period)
    {
        int turn = ++_turn;
        if (dueTime >= 0) _ = Wait(turn, dueTime, period);
        return true;
    }

    private async Task Wait(int turn, int wait, int period)
    {
        do
        {
            await Clock.Current.Delay(wait, CancellationToken.None).ConfigureAwait(false);
            if (turn != _turn) return;
            _call(_state);
            wait = period;
        }
        while (period > 0);
    }

    public void Dispose() => _turn++;
}
