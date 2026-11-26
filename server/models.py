
from sqlalchemy.orm import validates
from sqlalchemy.ext.hybrid import hybrid_property
from marshmallow import Schema, fields

from config import db, bcrypt


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(80),
        unique=True,
        nullable=False
    )

    _password_hash = db.Column(
        db.String(128),
        nullable=True
    )

    image_url = db.Column(db.String)
    bio = db.Column(db.Text)

    recipes = db.relationship(
        'Recipe',
        back_populates='user',
        cascade='all, delete-orphan'
    )

    @validates('username')
    def validate_username(self, key, username):
        if not isinstance(username, str) or not username.strip():
            raise ValueError('Username is required')

        return username.strip()

    @hybrid_property
    def password_hash(self):
        raise AttributeError(
            'Password hashes may not be viewed directly'
        )

    @password_hash.setter
    def password_hash(self, password):
        if not isinstance(password, str) or not password:
            raise ValueError('Password is required')

        hashed = bcrypt.generate_password_hash(
            password.encode('utf-8')
        )

        self._password_hash = hashed.decode('utf-8')

    def authenticate(self, password):
        if not isinstance(password, str) or not self._password_hash:
            return False

        return bcrypt.check_password_hash(
            self._password_hash,
            password.encode('utf-8')
        )

    def __repr__(self):
        return f'User {self.username}, ID: {self.id}'


class Recipe(db.Model):
    __tablename__ = 'recipes'

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(
        db.String(120),
        nullable=False
    )

    instructions = db.Column(
        db.Text,
        nullable=False
    )

    minutes_to_complete = db.Column(
        db.Integer,
        nullable=False
    )

    # Allow recipes without users for model tests
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=True
    )

    user = db.relationship(
        'User',
        back_populates='recipes'
    )

    @validates('title')
    def validate_title(self, key, title):
        if not isinstance(title, str) or not title.strip():
            raise ValueError('Title is required')

        return title.strip()

    @validates('instructions')
    def validate_instructions(self, key, instructions):
        if not isinstance(instructions, str):
            raise ValueError('Instructions are required')

        if len(instructions.strip()) < 50:
            raise ValueError(
                'Instructions must be at least 50 characters long'
            )

        return instructions.strip()

    @validates('minutes_to_complete')
    def validate_minutes(self, key, minutes):
        if isinstance(minutes, bool) or not isinstance(minutes, int):
            raise ValueError(
                'Minutes to complete must be an integer'
            )

        if minutes < 0:
            raise ValueError(
                'Minutes to complete cannot be negative'
            )

        return minutes

    def __repr__(self):
        return f'Recipe {self.title}, ID: {self.id}'


class UserSchema(Schema):
    id = fields.Int()
    username = fields.String()
    image_url = fields.String()
    bio = fields.String()


class RecipeSchema(Schema):
    id = fields.Int()
    title = fields.String()
    instructions = fields.String()
    minutes_to_complete = fields.Int()
    user_id = fields.Int()
    user = fields.Nested(UserSchema)
