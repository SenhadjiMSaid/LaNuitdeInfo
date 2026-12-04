# Disk I/O

Load when a finding's category is `disk-io` or the user mentions files, logs, CSV, reading/writing.

## Reopening files in loops
**Problem.** `File.AppendAllText(path, line)` / `open(path, "a")` / `fs.appendFileSync` per iteration: each call opens the file, seeks, writes, flushes and closes: syscalls and metadata updates for every line. Re-reading the same config file per item is the read-side variant.
**Recognise.** `gs-cs-file-io-in-loop`, `gs-py-file-append-in-loop`, `gs-js-sync-fs-in-loop`, `gs-php-http-in-loop` (`file_get_contents` on local paths).
**Fix.** Open once before the loop and write through the same (buffered) handle/`StreamWriter`/`fs.createWriteStream`; or collect lines and write once (`writelines`, `File.WriteAllLines`). Read invariant files once.
**Exceptions.** Each iteration genuinely targets a different file; crash-safety requirements that demand a flush per record (then say so and keep it).
**Risk.** Buffered writers must be flushed/closed (`using`, `with`, `finally`); interleaving with other writers of the same file; error handling mid-way.

## Streaming instead of loading
**Problem.** Loading a whole file to iterate it (`readlines()`, `read().splitlines()`, `File.ReadAllLines` on large inputs, `json.load` of huge documents).
**Recognise.** `gs-py-readlines-loop`.
**Fix.** Iterate the file object (`for line in f`), `File.ReadLines` (lazy) in C#, `readline`/streams in Node, `BufferedReader.lines()` in Java, streaming JSON/CSV parsers.
**Trade-off.** Streaming complicates random access and multi-pass algorithms.

## Buffering and flushing
Unbuffered writes (`FileOutputStream.write` byte by byte, `std::endl` in C++ loops which flushes every line, `flush()` after every record) multiply syscalls. Use buffered streams and flush at the end or at meaningful checkpoints.

## Formats
Text formats (CSV, JSON) are larger and slower to parse than columnar/binary formats (Parquet, Arrow) for analytical data. Suggest only when the data volume justifies the change.

## Measure
`measure.py` reports I/O operations and bytes per process tree. On Windows these are Job Object counters (all file/pipe/device I/O including cache hits); on Linux `ru_inblock/ru_oublock` count only I/O reaching the block layer (cache hits invisible, so repeated reads of a cached file may show 0). Neither is "physical disk energy". For file-level evidence, instrument the workload (count `open`/`write` calls) and report through `GREENSKILL_METRICS_FILE`.
