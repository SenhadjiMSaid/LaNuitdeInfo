using System.Globalization;
using System.Net.Http.Json;

namespace GreenDemo;

public sealed class BeforeImpl : IImpl
{
    public string BuildCsv(IReadOnlyList<Customer> customers)
    {
        string csv = "id;name;city;balance\n";
        foreach (var c in customers)
        {
            csv += c.Id + ";" + c.Name + ";" + c.City + ";" + c.Balance.ToString("F2", CultureInfo.InvariantCulture) + "\n";
        }
        return csv;
    }

    public async Task<decimal> TotalPriceAsync(Uri api, IReadOnlyList<int> productIds)
    {
        using var client = new HttpClient { BaseAddress = api };
        decimal total = 0;
        foreach (var id in productIds)
        {
            var price = await client.GetFromJsonAsync<PriceDto>($"prices/{id}");
            total += price!.Amount;
        }
        return total;
    }
}

public record PriceDto(int Id, decimal Amount);
