from miniorm import Database, ForeignKey, Integer, Model, Real, Text


class Author(Model):
    name = Text(unique=True)


class Book(Model):
    title = Text()
    author_id = ForeignKey(Author)
    pages = Integer(nullable=True)
    price = Real(default=9.99)


if __name__ == "__main__":
    Model.bind(Database())
    Author.create_table()
    Book.create_table()
    le_guin = Author(name="Ursula K. Le Guin").save()
    Book(title="A Wizard of Earthsea", author_id=le_guin.id, pages=183).save()
    Book(title="The Dispossessed", author_id=le_guin.id, pages=387, price=12.5).save()
    for b in Book.objects().filter(pages__gt=200).order_by("-price"):
        print(b, "by", b.related("author_id").name)
    print("books:", Book.objects().count())
