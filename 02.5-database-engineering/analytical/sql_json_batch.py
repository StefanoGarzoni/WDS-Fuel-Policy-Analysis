"""Bounded parameterized JSON row batches for SQL Server 2022.
No fixed-width ODBC array binding; destination types and exact readback remain authoritative.
"""
from datetime import date, datetime
from decimal import Decimal
import json
import re

MAX_UTF16_BYTES = 2 * 1024 * 1024
MAX_ROWS = 1000


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def quote(name):
    return '[' + name.replace(']', ']]') + ']'


def encode_value(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        require(value.is_finite(), 'Nonfinite decimal')
        return format(value, 'f')
    raise TypeError(type(value).__name__)


def payloads(rows, width, max_rows=MAX_ROWS, max_bytes=MAX_UTF16_BYTES):
    require(width > 0 and max_rows > 0 and max_bytes >= 4, 'Batch bounds')
    batch = []
    size = 4  # UTF-16 bytes for opening and closing brackets
    for row in rows:
        require(len(row) == width, 'JSON row width')
        text = json.dumps(list(row), ensure_ascii=False, separators=(',', ':'),
                          default=encode_value, allow_nan=False)
        n = len(text.encode('utf-16le'))
        require(n + 4 <= max_bytes, 'Single JSON row exceeds batch cap')
        extra = n + (2 if batch else 0)
        if batch and (len(batch) == max_rows or size + extra > max_bytes):
            yield '[' + ','.join(batch) + ']'
            batch, size, extra = [], 4, n
        batch.append(text)
        size += extra
    if batch:
        yield '[' + ','.join(batch) + ']'


def statement(table, columns):
    require(re.fullmatch(r'(?:wds\.[A-Za-z0-9_]+|#[A-Za-z0-9_]+)', table), 'Unsafe SQL target')
    require(columns and len(set(columns)) == len(columns), 'SQL column names')
    names = ','.join(quote(c) for c in columns)
    aliases = ','.join('j.c' + str(i) for i in range(len(columns)))
    projection = ','.join("c%d nvarchar(max) '$[%d]'" % (i, i) for i in range(len(columns)))
    return ('INSERT INTO ' + table + ' (' + names + ') SELECT ' + aliases
            + ' FROM OPENJSON(CAST(? AS nvarchar(max))) WITH (' + projection + ') AS j')


def insert(cur, table, columns, rows, guard=lambda: None):
    sql = statement(table, columns)
    cur.fast_executemany = False
    for text in payloads(rows, len(columns)):
        cur.execute(sql, text)
        while cur.nextset():
            pass
        guard()


def selftest():
    rows = [('x', 'é😀|\\\n' + 'a' * 711, None, '', date(2019, 1, 1), Decimal('1.000000000001')),
            ('y', 'tail ', 0, '"', date(2026, 12, 10), Decimal('-0.000000000001'))]
    p = list(payloads(rows, 6, max_rows=1))
    require(len(p) == 2 and json.loads(p[0])[0] == ['x', rows[0][1], None, '', '2019-01-01', '1.000000000001'], 'JSON roundtrip fixture')
    require(json.loads(p[1])[0][1:4] == ['tail ', 0, '"'], 'Whitespace/NULL fixture')
    q = list(payloads([('a' * 10,), ('b' * 10,)], 1, max_bytes=40))
    require(len(q) == 2 and all(len(x.encode('utf-16le')) <= 40 for x in q), 'Byte bounds fixture')
    require("c0 nvarchar(max) '$[0]'" in statement('#fixture', ['value']) and '[value]' in statement('#fixture', ['value']), 'SQL statement fixture')
    for test in (lambda: list(payloads([(1, 2)], 1)), lambda: list(payloads([('abc',)], 1, max_bytes=4)), lambda: statement('dbo.x;DROP TABLE x', ['x'])):
        try:
            test()
        except RuntimeError:
            pass
        else:
            raise AssertionError('Invalid input accepted')
    print('OPT06B_JSON_BATCH_SELF_TEST_PASS', flush=True)


def sql_fixture(conn):
    cur = conn.cursor()
    cur.execute('CREATE TABLE #opt06b_json_fixture (id INT NOT NULL PRIMARY KEY, payload NVARCHAR(4000) NOT NULL, flag VARCHAR(16) NOT NULL, optional INT NULL, stamp DATE NOT NULL, amount DECIMAL(38,12) NULL)')
    rows = [(1, 'short', '', None, date(2019, 1, 1), None),
            (2, 'é😀|\\\n' + 'a' * 711 + ' ', 'tail ', 0, date(2026, 12, 10), Decimal('1.000000000001')),
            (3, 'b' * 4000, 'x', -1, date(2020, 2, 29), Decimal('-0.000000000001'))]
    insert(cur, '#opt06b_json_fixture', ['id','payload','flag','optional','stamp','amount'], rows)
    got = [tuple(r) for r in cur.execute('SELECT id,payload,flag,optional,stamp,amount FROM #opt06b_json_fixture ORDER BY id')]
    require(got == rows, 'SQL JSON exact roundtrip fixture')
    cur.execute('DROP TABLE #opt06b_json_fixture')
    conn.commit()
    print('OPT06B_JSON_SQL_FIXTURE_PASS', flush=True)


if __name__ == '__main__':
    selftest()
