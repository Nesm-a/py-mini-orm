import re

OPS = {"eq": "=", "ne": "!=", "gt": ">", "gte": ">=", "lt": "<", "lte": "<=", "like": "LIKE"}


class Query:
    """Chainable queries. Each method returns a new Query, so a base query can be reused."""

    def __init__(self, model, where=None, order=None, limit=None, offset=None):
        self.model = model
        self._where = where or []
        self._order = order or []
        self._limit = limit
        self._offset = offset

    def _copy(self, **changes):
        state = dict(where=list(self._where), order=list(self._order), limit=self._limit, offset=self._offset)
        state.update(changes)
        return Query(self.model, **state)

    def filter(self, **conditions):
        where = list(self._where)
        for key, value in conditions.items():
            name, _, op = key.partition("__")
            if name != "id" and name not in self.model.fields:
                raise ValueError(f"{self.model.__name__} has no field {name!r}")
            if op and op not in OPS:
                raise ValueError(f"unknown lookup {op!r}")
            if value is None:
                where.append((f"{name} IS NULL", []))
            else:
                where.append((f"{name} {OPS[op or 'eq']} ?", [value]))
        return self._copy(where=where)

    def order_by(self, *names):
        order = []
        for n in names:
            col = n.lstrip("-")
            if not re.fullmatch(r"[A-Za-z_]+", col) or (col != "id" and col not in self.model.fields):
                raise ValueError(f"cannot order by {n!r}")
            order.append(f"{col} {'DESC' if n.startswith('-') else 'ASC'}")
        return self._copy(order=order)

    def limit(self, n, offset=None):
        return self._copy(limit=n, offset=offset)

    def _sql(self, select):
        sql = f"SELECT {select} FROM {self.model.table}"
        params = []
        if self._where:
            sql += " WHERE " + " AND ".join(c for c, _ in self._where)
            for _, p in self._where:
                params += p
        if self._order and select != "COUNT(*)":
            sql += " ORDER BY " + ", ".join(self._order)
        if self._limit is not None and select != "COUNT(*)":
            sql += " LIMIT ?"
            params.append(self._limit)
            if self._offset:
                sql += " OFFSET ?"
                params.append(self._offset)
        return sql, params

    def all(self):
        sql, params = self._sql("*")
        return [self.model._from_row(r) for r in self.model.db.execute(sql, params)]

    def first(self):
        rows = self.limit(1).all()
        return rows[0] if rows else None

    def count(self):
        sql, params = self._sql("COUNT(*)")
        return self.model.db.execute(sql, params).fetchone()[0]

    def __iter__(self):
        return iter(self.all())
