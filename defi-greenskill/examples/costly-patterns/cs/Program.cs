// gs-cs-linear-search-in-loop and gs-cs-redos-nested-quantifier. Usage: Costly <linear|redos>, VARIANT=before|after
using System.Text.RegularExpressions;

var after = Environment.GetEnvironmentVariable("VARIANT") == "after";
var mode = args.Length > 0 ? args[0] : "linear";

if (mode == "linear")
{
    // 40,000 order lines, 4,000 blocked customers (objects, the usual case in a web app).
    var blockedCustomers = Enumerable.Range(0, 20_000).Where(i => i % 5 == 0).Select(i => new Customer(i, $"c{i}")).ToList();
    var orders = Enumerable.Range(0, 40_000).Select(i => (Id: i, CustomerId: (i * 7) % 20_000, Amount: (i % 100) + 0.5m)).ToList();
    decimal total = 0; int kept = 0;
    if (after)
    {
        var blocked = blockedCustomers.Select(c => c.Id).ToHashSet();   // index once: O(1) membership
        foreach (var o in orders) if (!blocked.Contains(o.CustomerId)) { total += o.Amount; kept++; }
    }
    else
    {
        foreach (var o in orders) if (!blockedCustomers.Any(c => c.Id == o.CustomerId)) { total += o.Amount; kept++; } // O(n) scan each
    }
    Console.WriteLine($"{kept} {total}");
}
else
{
    var before = new Regex(@"^(\w+\s?)*$");
    var fixedRx = new Regex(@"^(?:\w+(?:\s\w+)*\s?)?$");
    var rx = after ? fixedRx : before;
    var samples = new[] { "hello world", "a b c ", "", "x  y", "bad!", "trailing ", "tab\tsep", new string('a', int.Parse(Environment.GetEnvironmentVariable("N") ?? "26")) + "!" };
    Console.WriteLine(string.Join(",", samples.Select(s => rx.IsMatch(s))));
}

record Customer(int Id, string Name);
