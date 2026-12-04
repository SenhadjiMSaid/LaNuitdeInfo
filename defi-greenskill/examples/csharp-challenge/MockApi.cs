using System.Net;
using System.Text;
using System.Text.Json;

namespace GreenDemo;

/// Local pricing web service. Counts requests and response bytes server-side (ground truth).
public sealed class MockApi : IDisposable
{
    private readonly HttpListener _listener = new();
    private readonly CancellationTokenSource _cts = new();
    public int Requests;
    public long ResponseBytes;
    public Uri BaseUri { get; }

    public MockApi()
    {
        var port = 20000 + Environment.ProcessId % 20000;
        BaseUri = new Uri($"http://localhost:{port}/");
        _listener.Prefixes.Add(BaseUri.ToString());
        _listener.Start();
        _ = Task.Run(LoopAsync);
    }

    private static decimal PriceOf(int id) => Math.Round(1m + (id * 37 % 1000) / 10m, 2);

    private async Task LoopAsync()
    {
        while (!_cts.IsCancellationRequested)
        {
            HttpListenerContext ctx;
            try { ctx = await _listener.GetContextAsync(); } catch { return; }
            Interlocked.Increment(ref Requests);
            var path = ctx.Request.Url!.AbsolutePath.Trim('/');
            object body;
            var status = 200;
            if (path.StartsWith("prices/") && int.TryParse(path[7..], out var id) && id < 100_000)
                body = new { id, amount = PriceOf(id) };
            else if (path == "prices" && ctx.Request.QueryString["ids"] is { } ids)
                body = ids.Split(',', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).Where(i => i < 100_000)
                          .Select(i => new { id = i, amount = PriceOf(i) }).ToArray();
            else { status = 404; body = new { error = "not found" }; }
            var bytes = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(body));
            Interlocked.Add(ref ResponseBytes, bytes.Length);
            ctx.Response.StatusCode = status;
            ctx.Response.ContentType = "application/json";
            await ctx.Response.OutputStream.WriteAsync(bytes);
            ctx.Response.Close();
        }
    }

    public void Dispose() { _cts.Cancel(); _listener.Stop(); _listener.Close(); }
}
