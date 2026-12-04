# Database

Load when a finding's category is `database` or the user mentions SQL, ORM, queries, N+1.

## N plus one
**Problem.** One query for a list, then one query per item (N+1): N round-trips, N parse/plan/execute cycles, N network latencies. Also N separate writes (`SaveChanges()`/`commit()`/`save()` per row).
**Recognise.** `gs-cs-db-query-in-loop`, `gs-py-db-query-in-loop`, `gs-js-db-query-in-loop`, `gs-java-db-query-in-loop`, `gs-php-db-query-in-loop`. Semantically, ORM lazy loading: accessing `order.Customer.Name` / `post.author.name` inside a loop over a collection triggers a query per item without any visible query call; check ORM logs.
**Fix.**
- Reads: one query with `JOIN`, `WHERE id IN (...)` / `= ANY($1)`, or eager loading (`Include`/`ThenInclude` EF Core, `select_related`/`prefetch_related` Django, `selectinload`/`joinedload` SQLAlchemy, `with()` Eloquent, `include` Prisma, `populate` Mongoose, `JOIN FETCH`/`@EntityGraph` JPA), then index rows in a dictionary.
- Writes: batch (`executemany`, `AddRange` + one `SaveChanges`, `bulk_create`, `createMany`, `saveAll`, JDBC `addBatch`), within one transaction.
**Preserve.** Ordering (add `ORDER BY`), rows for missing foreign keys (LEFT vs INNER JOIN), duplicate handling, transaction/locking semantics, triggers fired per row.
**Trade-offs.** A JOIN on one-to-many relationships multiplies rows (cartesian explosion) → use split queries / `IN` lists; very large `IN` lists → chunk (e.g. 500–1000 ids).
**Measure.** Count queries (ground truth): `sqlite3` `set_trace_callback`, SQLAlchemy `before_cursor_execute` event, Django `connection.queries`/`CaptureQueriesContext`, EF Core `LogTo`/interceptor, Hibernate statistics, Prisma `$on('query')`. Report `sql_queries` through `GREENSKILL_METRICS_FILE`.

## Filter in the database
**Problem.** Materialising a whole table then filtering in memory: `db.Users.ToList().Where(...)`, `Model.objects.all()` then a Python `if`, `SELECT *` then picking two columns.
**Recognise.** `gs-cs-materialize-then-query`; semantically any `ToList()/AsEnumerable()/fetchall()` before filtering.
**Fix.** Keep the query as `IQueryable`/queryset until the end; push `WHERE`, `LIMIT`, projections (`Select(x => new { x.Id, x.Name })`, `.values()`, `.only()`) to SQL.
**Risk.** Predicates not translatable to SQL (custom C# methods) fail or silently switch to client evaluation; collation/case-sensitivity can differ between SQL and in-memory comparisons.

## Unbounded results and columns
`SELECT *` and queries without `LIMIT`/pagination transfer and allocate data that is never used. Select needed columns; paginate (keyset pagination for deep pages); stream large exports with server-side cursors.

## Indexes
Read the plan before adding an index (`EXPLAIN` / `EXPLAIN ANALYZE`). An index speeds reads but costs storage and slows every write; never add one without plan evidence before and after.

## Connections
Open connections are expensive: use the pool, do not open/close a connection per row, do not raise pool size beyond what the database can serve.
