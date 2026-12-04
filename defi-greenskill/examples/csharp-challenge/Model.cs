namespace GreenDemo;

public record Customer(int Id, string Name, string City, decimal Balance);

public interface IImpl
{
    /// Builds a semicolon-separated export of the customers (one line per customer).
    string BuildCsv(IReadOnlyList<Customer> customers);

    /// Sums the price of every product id (ids may repeat) using the pricing web service.
    Task<decimal> TotalPriceAsync(Uri api, IReadOnlyList<int> productIds);
}
