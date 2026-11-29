from .fields import Field, ForeignKey
from .query import Query


class ModelMeta(type):
    def __new__(mcs, name, bases, attrs):
        cls = super().__new__(mcs, name, bases, attrs)
        fields = {}
        for base in bases:
            fields.update(getattr(base, "fields", {}))
        for key, value in attrs.items():
            if isinstance(value, Field):
                value.name = key
                fields[key] = value
        cls.fields = fields
        if "table" not in attrs and name != "Model":
            cls.table = name.lower() + "s"
        return cls


class Model(metaclass=ModelMeta):
    db = None  # set with Model.bind(db)
    fields = {}

    def __init__(self, **values):
        unknown = set(values) - set(self.fields) - {"id"}
        if unknown:
            raise TypeError(f"unknown fields: {', '.join(sorted(unknown))}")
        self.id = values.pop("id", None)
        for name, field in self.fields.items():
            raw = values.get(name, field.default() if callable(field.default) else field.default)
            setattr(self, name, field.validate(raw))

    @classmethod
    def bind(cls, db):
        Model.db = db

    @classmethod
    def create_table(cls):
        cols = ["id INTEGER PRIMARY KEY AUTOINCREMENT"] + [f.column_sql() for f in cls.fields.values()]
        cls.db.execute(f"CREATE TABLE IF NOT EXISTS {cls.table} ({', '.join(cols)})")
        cls.db.commit()

    @classmethod
    def _from_row(cls, row):
        return cls(**dict(row))

    def save(self):
        names = list(self.fields)
        values = [self.fields[n].validate(getattr(self, n)) for n in names]
        if self.id is None:
            marks = ", ".join("?" for _ in names)
            cur = self.db.execute(f"INSERT INTO {self.table} ({', '.join(names)}) VALUES ({marks})", values)
            self.id = cur.lastrowid
        else:
            sets = ", ".join(f"{n} = ?" for n in names)
            self.db.execute(f"UPDATE {self.table} SET {sets} WHERE id = ?", (*values, self.id))
        self.db.commit()
        return self

    def delete(self):
        if self.id is not None:
            self.db.execute(f"DELETE FROM {self.table} WHERE id = ?", (self.id,))
            self.db.commit()
            self.id = None

    @classmethod
    def get(cls, id):
        row = cls.db.execute(f"SELECT * FROM {cls.table} WHERE id = ?", (id,)).fetchone()
        return cls._from_row(row) if row else None

    @classmethod
    def objects(cls):
        return Query(cls)

    def related(self, field_name):
        """Follow a ForeignKey field to the object it points at."""
        field = self.fields[field_name]
        if not isinstance(field, ForeignKey):
            raise TypeError(f"{field_name} is not a ForeignKey")
        return field.model.get(getattr(self, field_name))

    def __repr__(self):
        vals = ", ".join(f"{n}={getattr(self, n)!r}" for n in self.fields)
        return f"{type(self).__name__}(id={self.id}, {vals})"
