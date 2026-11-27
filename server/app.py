
#!/usr/bin/env python3

from flask import request, session, make_response
from flask_restful import Resource
from sqlalchemy.exc import IntegrityError

from config import app, db, api
from models import User, Recipe, UserSchema, RecipeSchema


# Helper: Retrieve the authenticated user
def current_user():
    user_id = session.get('user_id')

    if user_id is None:
        return None

    return db.session.get(User, user_id)


# POST /signup
class Signup(Resource):

    def post(self):
        data = request.get_json(silent=True) or {}

        username = data.get('username')
        password = data.get('password')
        image_url = data.get('image_url')
        bio = data.get('bio')

        try:
            if not isinstance(password, str) or not password:
                raise ValueError('Password is required')

            # Create a new user
            user = User(
                username=username,
                image_url=image_url,
                bio=bio
            )

            # Hash the password using the setter
            user.password_hash = password

            # Save the new user
            db.session.add(user)
            db.session.commit()

            # Automatically log in after signup
            session['user_id'] = user.id

            return UserSchema().dump(user), 201

        except ValueError as error:
            db.session.rollback()
            return {'errors': [str(error)]}, 422

        except IntegrityError:
            db.session.rollback()
            return {
                'errors': ['Username already exists or required data is missing']
            }, 422


# GET /check_session
class CheckSession(Resource):

    def get(self):
        user = current_user()

        if user is None:
            return {
                'error': 'Not authorized'
            }, 401

        return UserSchema().dump(user), 200


# POST /login
class Login(Resource):

    def post(self):
        data = request.get_json(silent=True) or {}

        username = data.get('username')
        password = data.get('password')

        if not isinstance(username, str):
            return {
                'error': 'Invalid username or password'
            }, 401

        user = User.query.filter_by(
            username=username
        ).first()

        if user and user.authenticate(password):
            session['user_id'] = user.id

            return UserSchema().dump(user), 200

        # Do not retain a previous login after invalid credentials
        session.pop('user_id', None)

        return {
            'error': 'Invalid username or password'
        }, 401


# DELETE /logout
class Logout(Resource):

    def delete(self):
        if current_user() is None:
            return {
                'error': 'Not authorized'
            }, 401

        session.pop('user_id', None)

        return make_response('', 204)


# GET /recipes and POST /recipes
class RecipeIndex(Resource):

    def get(self):
        user = current_user()

        if user is None:
            return {
                'error': 'Not authorized'
            }, 401

        recipes = Recipe.query.all()

        return RecipeSchema(many=True).dump(recipes), 200

    def post(self):
        user = current_user()

        if user is None:
            return {
                'error': 'Not authorized'
            }, 401

        data = request.get_json(silent=True) or {}

        try:
            recipe = Recipe(
                title=data.get('title'),
                instructions=data.get('instructions'),
                minutes_to_complete=data.get('minutes_to_complete'),
                user_id=user.id
            )

            db.session.add(recipe)
            db.session.commit()

            return RecipeSchema().dump(recipe), 201

        except ValueError as error:
            db.session.rollback()
            return {'errors': [str(error)]}, 422

        except IntegrityError:
            db.session.rollback()
            return {
                'errors': ['Invalid recipe data']
            }, 422


# Register all API routes
api.add_resource(
    Signup,
    '/signup',
    endpoint='signup'
)

api.add_resource(
    CheckSession,
    '/check_session',
    endpoint='check_session'
)

api.add_resource(
    Login,
    '/login',
    endpoint='login'
)

api.add_resource(
    Logout,
    '/logout',
    endpoint='logout'
)

api.add_resource(
    RecipeIndex,
    '/recipes',
    endpoint='recipes'
)


if __name__ == '__main__':
    app.run(port=5555, debug=True)
