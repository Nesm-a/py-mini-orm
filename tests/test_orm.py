import pytest

from miniorm import Database, ForeignKey, Integer, Model, Real, Text


class Author(Model):
    name = Text(unique=True)


class Book(Model):
    title = Text()
    author_id = ForeignKey(Author)
    pages = Integer(nullable=True)
    price = Real(default=9.99)


@pytest.fixture(autouse=True)
def db():
    Model.bind(Database())
    Author.create_table()
    Book.create_table()
    yield Model.db
    Model.db.close()


def make_books():
    a = Author(name="A").save()
    for title, pages, price in [("Alpha", 100, 5), ("Beta", 300, 15), ("Gamma", 500, 10), ("Delta", None, 7)]:
        Book(title=title, author_id=a.id, pages=pages, price=price).save()
    return a


def test_table_name_and_defaults():
    assert Book.table == "books"
    b = Book(title="x", author_id=1)
    assert b.price == 9.99 and b.pages is None


def test_save_assigns_id_and_updates():
    a = Author(name="Sara").save()
    assert a.id == 1
    a.name = "Sara H"
    a.save()
    assert Author.get(1).name == "Sara H"
    assert Author.objects().count() == 1


def test_get_missing_and_delete():
    a = Author(name="x").save()
    a.delete()
    assert a.id is None
    assert Author.get(1) is None


def test_validation_errors():
    with pytest.raises(TypeError):
        Book(title=5, author_id=1)
    with pytest.raises(ValueError):
        Book(title=None, author_id=1)
    with pytest.raises(TypeError):
        Book(title="x", author_id=1, pages="many")
    with pytest.raises(TypeError):
        Book(title="x", author_id=1, colour="red")
    with pytest.raises(TypeError):
        Integer().convert(True)


def test_unique_and_foreign_key_constraints():
    import sqlite3
    Author(name="same").save()
    with pytest.raises(sqlite3.IntegrityError):
        Author(name="same").save()
    with pytest.raises(sqlite3.IntegrityError):
        Book(title="orphan", author_id=999).save()


def test_filter_lookups_and_chaining():
    make_books()
    q = Book.objects()
    assert [b.title for b in q.filter(pages__gte=300).order_by("title")] == ["Beta", "Gamma"]
    assert q.filter(price__lt=8).count() == 2
    assert [b.title for b in q.filter(title__like="%a")] == ["Alpha", "Beta", "Gamma", "Delta"]
    assert [b.title for b in q.filter(pages=None)] == ["Delta"]
    base = q.filter(price__gt=5)
    assert base.count() == 3 and q.count() == 4  # filter() returns a new query


def test_order_limit_offset_first():
    make_books()
    q = Book.objects().order_by("-price")
    assert [b.title for b in q.limit(2)] == ["Beta", "Gamma"]
    assert [b.title for b in q.limit(2, offset=2)] == ["Delta", "Alpha"]
    assert q.first().title == "Beta"
    assert Book.objects().filter(title="nope").first() is None


def test_bad_query_arguments():
    with pytest.raises(ValueError):
        Book.objects().filter(colour="red")
    with pytest.raises(ValueError):
        Book.objects().filter(pages__between=3)
    with pytest.raises(ValueError):
        Book.objects().order_by("title; DROP TABLE books")


def test_values_are_parameterised():
    a = Author(name="Robert'); DROP TABLE authors;--").save()
    assert Author.get(a.id).name.startswith("Robert")
    assert Author.objects().filter(name=a.name).count() == 1


def test_related():
    a = make_books()
    assert Book.objects().first().related("author_id").name == "A"
    with pytest.raises(TypeError):
        Book.objects().first().related("title")
