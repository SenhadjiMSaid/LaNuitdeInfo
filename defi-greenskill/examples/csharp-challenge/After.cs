using System.Globalization;
using System.Net.Http.Json;
using System.Text;

namespace GreenDemo;

public sealed class AfterImpl : IImpl
{
    // GreenSkill (gs-cs-httpclient-per-call): one pooled HttpClient for the whole process.
    private static readonly HttpClient Http = new();

    public string BuildCsv(IReadOnlyList<Customer> customers)
    {
        // GreenSkill (gs-cs-string-concat-in-loop): a single growing buffer instead of copying the
        // whole string on every iteration. Pre-sized with a rough per-line estimate.
        var sb = new StringBuilder("id;name;city;balance\n", 32 + customers.Count * 40);
        foreach (var c in customers)
        {
            sb.Append(c.Id).Append(';').Append(c.Name).Append(';').Append(c.City).Append(';')
              .Append(c.Balance.ToString("F2", CultureInfo.InvariantCulture)).Append('\n');
        }
        return sb.ToString();
    }

    public async Task<decimal> TotalPriceAsync(Uri api, IReadOnlyList<int> productIds)
    {
        // GreenSkill (gs-cs-http-in-loop): ask once for the distinct ids through the batch endpoint,
        // then sum locally (duplicates keep their multiplicity, a missing id still fails).
        var distinct = productIds.Distinct().ToArray();
        if (distinct.Length == 0) return 0m;
        var prices = await Http.GetFromJsonAsync<PriceDto[]>(new Uri(api, $"prices?ids={string.Join(',', distinct)}"));
        var byId = prices!.ToDictionary(p => p.Id, p => p.Amount);
        decimal total = 0;
        foreach (var id in productIds)
        {
            if (!byId.TryGetValue(id, out var amount)) throw new HttpRequestException($"price {id} not found");
            total += amount;
        }
        return total;
    }
}
