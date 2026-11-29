# py-mini-orm

A tiny ORM on top of SQLite written to learn how ORMs work: a metaclass collects typed fields, models create their own tables, and a chainable query builder supports filter lookups (gt, lte, like and so on), ordering, limit and offset, count and first. It validates field types, follows foreign keys and uses parameterised queries so values cannot inject SQL. It has no migrations, joins or many-to-many support, so it is not a replacement for a real ORM.

This is a practice project I wrote while learning. It is not production code and was not part of any job or team project.

## Run

```
python example.py
```

## Test

```
pytest
```
