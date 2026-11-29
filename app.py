""" Main application module. """
import secrets
import sqlite3
from datetime import datetime
from flask import (
    Flask,
    abort,
    redirect,
    render_template,
    request,
    session,
)
import config
import recipes
import users

app = Flask(__name__)
app.secret_key = config.SECRET_KEY


def require_login():
    """Checks user is logged in before allowing access a route."""
    if "user_id" not in session:
        abort(403)


def check_csrf():
    """Checks form submission has matching security token with the user's session."""
    if request.form.get("csrf_token") != session.get("csrf_token"):
        abort(403)


def get_flash_messages():
    """Flash messages stored in session for error and confirmation messages."""
    message = session.pop("message", None)
    message_type = session.pop("message_type", None)

    return message, message_type


def validate_recipe_fields(title, description, ingredients, instructions):
    """Validate required recipe fields and their maximum lengths."""
    fields = [
        (title, "Recipe title", 50),
        (description, "Recipe description", 80),
        (ingredients, "Ingredients", 500),
        (instructions, "Recipe instructions", 500),
    ]

    for value, label, max_length in fields:
        if not value:
            return f"{label} is required."
        if len(value) > max_length:
            return f"{label} must be at most {max_length} characters."

    return None


def validate_recipe_form():
    """Validate form entries for new recipe."""
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    ingredients = request.form.get("ingredients", "").strip()
    instructions = request.form.get("instructions", "").strip()

    message = validate_recipe_fields(
        title, description, ingredients, instructions
    )

    return {
        "title": title,
        "description": description,
        "ingredients": ingredients,
        "instructions": instructions,
        "message": message,
    }


@app.template_filter("eu_datetime")
def eu_datetime(value):
    """Display time format in EU standard."""
    dt = datetime.strptime(value, "%Y-%m-%d %H:%M")
    return dt.strftime("%d.%m.%Y %H:%M")


@app.route("/")
def index():
    """Display the main page."""
    message, message_type = get_flash_messages()

    all_recipes = recipes.get_recipes()

    return render_template(
        "index.html",
        message=message,
        message_type=message_type,
        recipes=all_recipes,
    )


@app.route("/find_recipe")
def find_recipe():
    """Search form for recipes by search term."""
    search = request.args.get("search", "").strip()

    if len(search) > 50:
        abort(400)

    if search:
        all_recipes = recipes.find_recipes(search)
    else:
        all_recipes = recipes.get_recipes()

    return render_template(
        "index.html",
        recipes=all_recipes,
        search=search
    )


@app.route("/recipe/<int:recipe_id>")
def show_recipe(recipe_id):
    """Processes information needed to display a single recipe page."""
    recipe = recipes.get_recipe(recipe_id)

    if not recipe:
        abort(404)

    message, message_type = get_flash_messages()

    return render_template(
        "show_recipe.html",
        recipe=recipe,
        message=message,
        message_type=message_type,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    """Displays and processes the login form for the application."""
    if request.method == "GET":
        message, message_type = get_flash_messages()
        username = session.pop("login_username", "")

        return render_template(
            "login.html",
            message=message,
            message_type=message_type,
            username=username,
        )

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    if not username or not password:
        session["message"] = "Username and password are required."
        session["message_type"] = "error"
        session["login_username"] = username
        return redirect("/login")


    if len(username) > 15 or len(password) > 24:
        session["message"] = "Username or password is too long."
        session["message_type"] = "error"
        session["login_username"] = username
        return redirect("/login")


    user = users.check_login(username, password)

    if user:
        session.pop("login_username", None)
        session["user_id"] = user["id"]
        session["username"] = username
        session["csrf_token"] = secrets.token_hex(16)
        return redirect("/")

    session["message"] = "Incorrect username or password!"
    session["message_type"] = "error"
    session["login_username"] = username
    return redirect("/login")


@app.route("/logout", methods=["GET", "POST"])
def logout():
    """Logs out user and clears their login session information."""

    if request.method == "GET":
        return redirect("/")

    require_login()
    check_csrf()

    session.clear()

    return redirect("/")


@app.route("/register")
def register():
    """Displays the registration page."""
    message, message_type = get_flash_messages()
    username = session.pop("register_username", "")

    return render_template(
        "register.html", 
        message=message,
        message_type=message_type,
        username=username,
    )


@app.route("/create", methods=["POST"])
def create():
    """Processes the registered information and handles account creation."""
    username = request.form["username"].strip()
    password1 = request.form["password1"]
    password2 = request.form["password2"]

    if not username:
        message = "Username is required."
        session.pop("register_username", None)

    elif len(username) < 3 or len(username) > 15:
        message = "Username must be between 3 and 15 characters."

    elif users.get_user_username(username):
        message = "Username already exists!"

    elif not password1 or not password1.strip():
        message = "Password cannot be empty or contain only spaces!"

    elif len(password1) < 8 or len(password1) > 24:
        message = "Password must be between 8 and 24 characters."

    elif not password2:
        message = "Please confirm your password!"

    elif password1 != password2:
        message = "Passwords are not the same!"

    else:
        message = None

    if message:
        session["message"] = message
        session["message_type"] = "error"

        if username:
            session["register_username"] = username

        return redirect("/register")

    try:
        users.create_user(username, password1)
    except sqlite3.IntegrityError:
        session["message"] = "Username is already taken!"
        session["message_type"] = "error"
        return redirect("/register")

    session["message"] = "Account has been created successfully!"
    session["message_type"] = "success"
    return redirect("/")


@app.route("/user/<int:user_id>")
def show_user(user_id):
    """Displays user's profile page passing it to a template."""
    user = users.get_user_id(user_id)

    if not user:
        abort(404)

    latest_recipe = recipes.get_latest_recipe(user_id)
    user_recipes = users.get_recipes(user_id)

    return render_template(
        "show_user.html",
        user=user,
        recipes=user_recipes,
        latest_recipe=latest_recipe,
    )


@app.route("/new_recipe")
def new_recipe():
    """Displays form for creating a new recipe."""
    require_login()

    message, message_type = get_flash_messages()

    return render_template(
        "new_recipe.html",
        message=message,
        message_type=message_type,
        title="",
        description="",
        ingredients="",
        instructions="",
    )


@app.route("/create_recipe", methods=["POST"])
def create_recipe():
    """Handles submitting and creating a new recipe with new_recipe()."""
    require_login()
    check_csrf()

    form = validate_recipe_form()

    if form["message"]:
        return render_template(
            "new_recipe.html",
            message=form["message"],
            message_type="error",
            title=form["title"],
            description=form["description"],
            ingredients=form["ingredients"],
            instructions=form["instructions"],
        )

    user_id = session["user_id"]

    recipes.add_recipe(
        user_id,
        form,
    )

    session.pop("recipe_form", None)
    session["message"] = "Recipe created successfully!"
    session["message_type"] = "success"

    return redirect("/")


@app.route("/edit_recipe/<int:recipe_id>")
def edit_recipe(recipe_id):
    """Lets user edit a recipe. It checks the user is logged in and the owner."""
    require_login()

    recipe = recipes.get_recipe(recipe_id)

    if not recipe:
        abort(404)

    if recipe["user_id"] != session.get("user_id"):
        abort(403)

    return render_template(
        "edit_recipe.html",
        recipe=recipe,
    )


@app.route("/update_recipe", methods=["POST"])
def update_recipe():
    """Updates recipe on form submission. Checks user logged in and verifies the submission.""" 
    require_login()
    check_csrf()

    recipe_id = request.form.get("recipe_id", type=int)

    if recipe_id is None:
        abort(400)

    recipe = recipes.get_recipe(recipe_id)

    if not recipe:
        abort(404)

    if recipe["user_id"] != session.get("user_id"):
        abort(403)

    form = validate_recipe_form()

    if form["message"]:
        recipe_data = dict(recipe)

        recipe_data["title"] = form["title"]
        recipe_data["description"] = form["description"]
        recipe_data["ingredients"] = form["ingredients"]
        recipe_data["instructions"] = form["instructions"]

        return render_template(
            "edit_recipe.html",
            recipe=recipe_data,
            message=form["message"],
            message_type="error",
        )

    recipes.update_recipe(recipe_id, form)

    session["message"] = "Recipe updated successfully!"
    session["message_type"] = "success"

    return redirect("/recipe/" + str(recipe_id))


@app.route("/remove_recipe/<int:recipe_id>", methods=["GET", "POST"])
def remove_recipe(recipe_id):
    """Removes recipe. Validates and verifies user, then displays a delete confirmation page."""
    require_login()

    recipe = recipes.get_recipe(recipe_id)

    if not recipe:
        abort(404)

    if recipe["user_id"] != session.get("user_id"):
        abort(403)

    if request.method == "GET":
        return render_template(
            "remove_recipe.html",
            recipe=recipe,
        )

    if request.method == "POST":
        check_csrf()

        if "remove" in request.form:
            recipes.remove_recipe(recipe_id)
            return redirect("/")

    return redirect("/recipe/" + str(recipe_id))
