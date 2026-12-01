WITH nums(v) AS (
  SELECT value FROM json_each('[' || replace(trim(readfile('/dev/stdin'), char(10)), char(10), ',') || ']')
),
pick(v) AS MATERIALIZED (
  SELECT v FROM nums GROUP BY v ORDER BY count(*) DESC, v LIMIT 3
)
SELECT x.v * y.v * z.v FROM pick x, pick y, pick z WHERE x.v < y.v AND y.v < z.v;
