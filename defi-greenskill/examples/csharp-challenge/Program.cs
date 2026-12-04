using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using GreenDemo;

// Usage:  dotnet run -c Release -- <csv|http|selftest>     (VARIANT=before|after selects the implementation)
var variant = Environment.GetEnvironmentVariable("VARIANT") ?? "after";
IImpl impl = variant == "before" ? new BeforeImpl() : new AfterImpl();
var mode = args.Length > 0 ? args[0] : "csv";

static List<Customer> Customers(int n) => Enumerable.Range(0, n)
    .Select(i => new Customer(i, $"customer-{i}", $"city-{i % 97}", (i * 7919 % 100000) / 100m)).ToList();
static string Sha(string s) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(s)))[..16];
static void Metrics(object m)
{
    var path = Environment.GetEnvironmentVariable("GREENSKILL_METRICS_FILE");
    if (path is not null) File.WriteAllText(path, JsonSerializer.Serialize(m));
}

switch (mode)
{
    case "csv":
    {
        var csv = impl.BuildCsv(Customers(20_000));
        Console.WriteLine($"lines={csv.Count(ch => ch == '\n')} length={csv.Length} sha={Sha(csv)}");
        break;
    }
    case "http":
    {
        using var api = new MockApi();
        var ids = Enumerable.Range(0, 1_000).Select(i => i * 31 % 150).ToList(); // 1000 lines, 150 distinct products
        var total = await impl.TotalPriceAsync(api.BaseUri, ids);
        Console.WriteLine($"total={total.ToString(CultureInfo.InvariantCulture)}");
        Metrics(new { http_requests = api.Requests, http_response_bytes = api.ResponseBytes });
        break;
    }
    case "selftest":
    {
        // Characterisation checks: run with VARIANT=before and VARIANT=after, both must print OK.
        void Check(bool ok, string what) { if (!ok) { Console.WriteLine($"FAIL {what}"); Environment.Exit(1); } }
        Check(impl.BuildCsv([]) == "id;name;city;balance\n", "csv empty");
        Check(impl.BuildCsv([new(1, "a;b", "Paris", 1.005m)]) == "id;name;city;balance\n1;a;b;Paris;1.00\n" ||
              impl.BuildCsv([new(1, "a;b", "Paris", 1.005m)]) == "id;name;city;balance\n1;a;b;Paris;1.01\n", "csv format");
        Check(Sha(impl.BuildCsv(Customers(500))) == Sha(new BeforeImpl().BuildCsv(Customers(500))), "csv golden");
        using var api = new MockApi();
        Check(await impl.TotalPriceAsync(api.BaseUri, []) == 0m, "http empty");
        Check(await impl.TotalPriceAsync(api.BaseUri, [3, 3, 5]) == 2 * (1m + 11.1m) + (1m + 18.5m), "http duplicates");
        var threw = false;
        try { await impl.TotalPriceAsync(api.BaseUri, [100_001]); } catch (HttpRequestException) { threw = true; }
        Check(threw, "http missing id throws HttpRequestException");
        Console.WriteLine($"OK ({variant})");
        break;
    }
}
