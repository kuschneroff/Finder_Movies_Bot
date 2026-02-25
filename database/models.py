from peewee import SqliteDatabase, Model, BigIntegerField, CharField, DateTimeField, ForeignKeyField, TextField, IntegerField, FloatField, BooleanField
import datetime

database = SqliteDatabase('movies.db')

class BaseModel(Model):
    class Meta:
        database = database

class User(BaseModel):
    user_id = BigIntegerField(unique=True)
    username = CharField(null=True)
    first_name = CharField()
    created_at = DateTimeField(default=datetime.datetime.now)

class SearchHistory(BaseModel):
    user = ForeignKeyField(User, backref='searches')
    command = CharField()
    query = TextField()
    search_date = DateTimeField(default=datetime.datetime.now)

class MovieHistory(BaseModel):
    search = ForeignKeyField(SearchHistory, backref='movies')
    movie_id = IntegerField()
    title = CharField()
    description = TextField(null=True)
    rating = FloatField(null=True)
    year = IntegerField(null=True)
    genre = CharField(null=True)
    age_rating = CharField(null=True)
    poster_url = TextField(null=True)
    watched = BooleanField(default=False)

def create_tables():
    database.create_tables([User, SearchHistory, MovieHistory])
    return database