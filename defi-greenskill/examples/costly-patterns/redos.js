// gs-js-redos-nested-quantifier: validate "words separated by spaces" on user input.
const before = /^(\w+\s?)*$/;   // nested quantifier: exponential on a near-miss
const afterExact = /^(?:\w+(?:\s\w+)*\s?)?$/; // exactly the same language as `before`, linear
const re = process.env.VARIANT === "after" ? afterExact : before;
const samples = ["hello world", "a b c ", "", "x  y", "bad!", "trailing ", "tab\tsep", "aaaaaaaaaaaaaaaaaaaaaaaaa!"];
const adversarial = "a".repeat(Number(process.env.N || 28)) + "!"; // one crafted request
const out = samples.map(s => re.test(s));
out.push(re.test(adversarial));
console.log(JSON.stringify(out));
