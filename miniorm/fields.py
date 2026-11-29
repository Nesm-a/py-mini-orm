class Field:
    sql_type = "TEXT"

    def __init__(self, nullable=False, default=None, unique=False):
        self.nullable = nullable
        self.default = default
        self.unique = unique
        self.name = None

    def column_sql(self):
        parts = [self.name, self.sql_type]
        if not self.nullable:
            parts.append("NOT NULL")
        if self.unique:
            parts.append("UNIQUE")
        return " ".join(parts)

    def validate(self, value):
        if value is None:
            if not self.nullable:
                raise ValueError(f"{self.name} cannot be empty")
            return None
        return self.convert(value)

    def convert(self, value):
        return value


class Text(Field):
    def convert(self, value):
        if not isinstance(value, str):
            raise TypeError(f"{self.name} must be text, got {type(value).__name__}")
        return value


class Integer(Field):
    sql_type = "INTEGER"

    def convert(self, value):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{self.name} must be an integer, got {type(value).__name__}")
        return value


class Real(Field):
    sql_type = "REAL"

    def convert(self, value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{self.name} must be a number, got {type(value).__name__}")
        return float(value)


class ForeignKey(Integer):
    def __init__(self, model, **kw):
        super().__init__(**kw)
        self.model = model

    def column_sql(self):
        return super().column_sql() + f" REFERENCES {self.model.table}(id)"
