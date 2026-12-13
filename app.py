""" Main application module. """
import math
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
    url_for,
)
import config
import recipes
import users

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

MAX_IMAGE_SIZE = 5 * 1024 * 1024

@app.before_request
def ensure_csrf_token():
    """Generates a random token if one doesn't already exist in the session."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)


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


def is_valid_png(data):
    """Basic check if data appears to be valid PNG image and within size limit."""
    if not data or len(data) > MAX_IMAGE_SIZE:
        return False

    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False

    return True


def validate_recipe_fields(title, description, ingredients, instructions):
    """Validate required recipe fields and their maximum lengths."""
    fields = [
        (title, "Recipe title", 80),
        (description, "Recipe description", 180),
        (ingredients, "Ingredients", 500),
        (instructions, "Recipe instructions", 500),
    ]

    for value, label, max_length in fields:
        if not value:
            return f"{label} is required."
        if len(value) > max_length:
            return f"{label} must be at most {max_length} characters."

    return None


def validate_recipe_categories(selected_categories, all_categories):
    """Validate and return selected recipe categories."""
    categories = []

    for entry in selected_categories:
        if not entry:
            continue

        parts = entry.split(":", 1)

        if len(parts) != 2:
            abort(400)

        category_type, value = parts

        if category_type not in all_categories:
            abort(403)

        if value not in all_categories[category_type]:
            abort(403)

        categories.append((category_type, value))

    return categories


def validate_required_categories(all_categories, categories):
    """Check every category group has a selection."""
    selected_groups = {category_type for category_type, value in categories}

    for group in all_categories:
        if group not in selected_groups:
            return f"Please select an option for {group}."

    return None


def validate_recipe_form():
    """Validate form entries for new recipe."""
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    ingredients = request.form.get("ingredients", "").strip()
    instructions = request.form.get("instructions", "").strip()

    all_categories = recipes.get_all_categories()
    selected_categories = request.form.getlist("categories")

    message = validate_recipe_fields(
        title, description, ingredients, instructions
    )

    categories = validate_recipe_categories(
        selected_categories, all_categories
    )

    if not message:
        message = validate_required_categories(all_categories, categories)

    return {
        "title": title,
        "description": description,
        "ingredients": ingredients,
        "instructions": instructions,
        "all_categories": all_categories,
        "selected_categories": selected_categories,
        "categories": categories,
        "message": message,
    }


@app.template_filter("eu_datetime")
def eu_datetime(value):
    """Display time format in EU standard."""
    dt = datetime.strptime(value, "%Y-%m-%d %H:%M")
    return dt.strftime("%d.%m.%Y %H:%M")


@app.route("/")
@app.route("/<int:page>")
def index(page=1):
    """Homepage displaying and searching recipes."""

    message, message_type = get_flash_messages()
    query = request.args.get("query", "").strip()

    if len(query) > 80:
        abort(400)

    categories = recipes.get_all_categories()
    selected_categories = []

    for category_type, values in categories.items():
        entry = request.args.get(f"category_{category_type}", "all")

        if entry == "all":
            continue

        parts = entry.split(":", 1)

        if len(parts) != 2:
            abort(400)

        if parts[0] != category_type or parts[1] not in values:
            abort(400)

        selected_categories.append((parts[0], parts[1]))

    page_size = 10

    if selected_categories:
        total_recipes = recipes.count_recipes_by_categories(
            selected_categories, query
        )
        paginated_recipes = recipes.find_recipes_by_categories_paginated(
            selected_categories, query, page, page_size
        )

    elif query:
        total_recipes = recipes.count_found_recipes(query)
        paginated_recipes = recipes.find_recipes_paginated(
            query, page, page_size
        )

    else:
        total_recipes = recipes.count_recipes()
        paginated_recipes = recipes.get_recipes_paginated(
            page, page_size
        )

    page_count = max(math.ceil(total_recipes / page_size), 1)

    pagination_args = {"query": query}

    for category_type, value in selected_categories:
        pagination_args[f"category_{category_type}"] = (
            f"{category_type}:{value}"
        )

    if page < 1:
        return redirect(url_for("index"))

    if page > page_count:
        return redirect(
            url_for("index", page=page_count, **pagination_args)
        )


    return render_template(
        "index.html",
        message=message,
        message_type=message_type,
        query=query,
        recipes=paginated_recipes,
        total_recipes=total_recipes,
        categories=categories,
        selected_categories=[
            f"{category_type}:{value}"
            for category_type, value in selected_categories
        ],
        page=page,
        page_count=page_count,
    )


@app.route("/recipe/<int:recipe_id>")
def show_recipe(recipe_id):
    """Processes information needed to display a single recipe page."""
    recipe = recipes.get_recipe(recipe_id)

    if not recipe:
        abort(404)

    message, message_type = get_flash_messages()

    categories = recipes.get_categories(recipe_id)
    comments = recipes.get_latest_comment(recipe_id)
    comment_count = recipes.count_comments(recipe_id)
    ratings = recipes.get_ratings(recipe_id)
    average_rating, rating_count = recipes.get_rating(recipe_id)

    user_rating = None
    if session.get("user_id"):
        user_rating = recipes.get_user_rating(
            recipe_id, session["user_id"]
        )

    has_image = recipe["image"] is not None

    return render_template(
        "show_recipe.html",
        recipe=recipe,
        message=message,
        message_type=message_type,
        categories=categories,
        comments=comments,
        comment_count=comment_count,
        ratings=ratings,
        average_rating=average_rating,
        rating_count=rating_count,
        user_rating=user_rating,
        has_image=has_image,
    )


@app.route("/recipe/<int:recipe_id>/comments")
@app.route("/recipe/<int:recipe_id>/comments/<int:page>")
def show_comments(recipe_id, page=1):
    """Displays comments for a recipe."""
    recipe = recipes.get_recipe(recipe_id)
    comment_count = recipes.count_comments(recipe_id)

    if not recipe:
        abort(404)

    page_size = 10
    page_count = max(math.ceil(recipes.count_comments(recipe_id) / page_size), 1)

    if page < 1:
        return redirect(url_for("show_comments", recipe_id=recipe_id))

    if page > page_count:
        return redirect(
            url_for("show_comments", recipe_id=recipe_id, page=page_count)
        )
    
    comments = recipes.get_comments(recipe_id, page, page_size)

    return render_template(
        "show_comments.html",
        recipe=recipe,
        comments=comments,
        comment_count=comment_count,
        page=page,
        page_count=page_count,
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

    check_csrf()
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
    check_csrf()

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
@app.route("/user/<int:user_id>/<int:page>")
def show_user(user_id, page=1):
    """Displays user's profile page passing it to a template."""
    user = users.get_user_id(user_id)

    if not user:
        abort(404)

    latest_recipe = recipes.get_latest_recipe(user_id)

    page_size = 10
    total_recipes = users.count_recipes(user_id)
    page_count = max(math.ceil(total_recipes / page_size), 1)

    if page < 1:
        return redirect(url_for("show_user", user_id=user_id))

    if page > page_count:
        return redirect(
            url_for("show_user", user_id=user_id, page=page_count)
        )

    paginated_recipes = users.get_recipes_paginated(
        user_id, page, page_size
    )

    return render_template(
        "show_user.html",
        user=user,
        recipes=paginated_recipes,
        latest_recipe=latest_recipe,
        total_recipes=total_recipes,
        page=page,
        page_count=page_count,
    )


@app.route("/new_recipe")
def new_recipe():
    """Displays form for creating a new recipe."""
    require_login()

    categories = recipes.get_all_categories()

    message, message_type = get_flash_messages()

    return render_template(
        "new_recipe.html",
        message=message,
        message_type=message_type,
        title="",
        description="",
        ingredients="",
        instructions="",
        categories=categories,
        selected_categories=[],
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
            categories=form["all_categories"],
            selected_categories=form["selected_categories"],
        )

    user_id = session["user_id"]

    recipes.add_recipe(
        user_id,
        form,
        form["categories"],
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

    all_categories = recipes.get_all_categories()
    categories = {}
    for group in all_categories:
        categories[group] = ""
    for entry in recipes.get_categories(recipe_id):
        categories[entry["category_type"]] = entry ["value"]

    return render_template(
        "edit_recipe.html",
        recipe=recipe,
        categories=categories,
        all_categories=all_categories,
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

    categories = {
        group: ""
        for group in form["all_categories"]
    }

    for category_type, value in form["categories"]:
        categories[category_type] = value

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
            categories=categories,
            all_categories=form["all_categories"],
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


@app.route("/create_comment", methods=["POST"])
def create_comment():
    """Creates a recipe comment. Verifies and validates user and the form submission."""
    require_login()
    check_csrf()

    recipe_id = request.form.get("recipe_id", type=int)

    if recipe_id is None:
        abort(400)

    recipe = recipes.get_recipe(recipe_id)

    if not recipe:
        abort(404)

    user_id = session["user_id"]
    comment = request.form.get("comment", "").strip()

    if not comment:
        session["message"] = "Comments cannot be empty."
        session["message_type"] = "error"
        return redirect("/recipe/" + str(recipe_id))

    if len(comment) > 200:
        session["message"] = "Comments must be at most 200 characters."
        session["message_type"] = "error"
        return redirect("/recipe/" + str(recipe_id))

    recipes.add_comment(recipe_id, user_id, comment)

    session["message"] = "Comment added successfully."
    session["message_type"] = "success"

    return redirect("/recipe/" + str(recipe_id))


@app.route("/edit_comment/<int:comment_id>", methods=["GET", "POST"])
def edit_comment(comment_id):
    """Handles editing a comment. Checks user is logged in and verifies they own it."""
    require_login()

    comment = recipes.get_comment_by_id(comment_id)

    if not comment:
        abort(404)

    if comment["user_id"] != session.get("user_id"):
        abort(403)

    if request.method == "GET":
        return render_template(
            "edit_comment.html",
            comment=comment,
        )

    check_csrf()

    if "back" in request.form:
        return redirect("/recipe/" + str(comment["recipe_id"]))

    new_comment = request.form.get("comment", "").strip()

    if not new_comment:
        session["message"] = "Comment cannot be empty."
        session["message_type"] = "error"
        return render_template(
            "edit_comment.html",
            comment=comment,
            comment_text=new_comment,
        )

    if len(new_comment) > 200:
        session["message"] = "Comment cannot exceed 200 characters."
        session["message_type"] = "error"
        return render_template(
            "edit_comment.html",
            comment=comment,
            comment_text=new_comment,
            message=session["message"],
            message_type=session["message_type"],
        )

    recipes.update_comment(
        comment["id"],
        session["user_id"],
        new_comment,
    )

    session["message"] = "Comment updated successfully!"
    session["message_type"] = "success"

    return redirect("/recipe/" + str(comment["recipe_id"]))


@app.route("/remove_comment/<int:comment_id>", methods=["GET", "POST"])
def remove_comment(comment_id):
    """Handles comment removal. Checks user logged in, verifies ownership, and asks confirmation."""
    require_login()

    comment = recipes.get_comment_by_id(comment_id)

    if not comment:
        abort(404)

    if comment["user_id"] != session.get("user_id"):
        abort(403)

    if request.method == "GET":
        return render_template(
            "remove_comment.html",
            comment=comment,
        )

    check_csrf()

    if "remove" in request.form:
        recipes.remove_comment(comment_id, session["user_id"])

        session["message"] = "Comment removed successfully."
        session["message_type"] = "success"

        return redirect("/recipe/" + str(comment["recipe_id"]))

    return redirect("/recipe/" + str(comment["recipe_id"]))


@app.route("/create_rating", methods=["POST"])
def create_rating():
    """Handles rating submission for a recipe. Checks user is logged in and verifies submission."""
    require_login()
    check_csrf()

    recipe_id = request.form.get("recipe_id", type=int)
    rating = request.form.get("rating", type=int)

    if recipe_id is None:
        abort(400)

    recipe = recipes.get_recipe(recipe_id)
    if not recipe:
        abort(404)

    if rating is None:
        session["message"] = "Rating is required."
        session["message_type"] = "error"
        return redirect("/recipe/" + str(recipe_id))

    if not 1 <= rating <= 5:
        abort(400)

    user_id = session["user_id"]

    existing_rating = recipes.get_user_rating(recipe_id, user_id)
    if existing_rating:
        abort(409, description="You have already rated this recipe.")

    recipes.add_rating(recipe_id, user_id, rating)

    return redirect("/recipe/" + str(recipe_id))


@app.route("/edit_rating", methods=["POST"])
def edit_rating():
    """Handles editing recipe rating. Checks user is logged in and verifies rating ownership."""
    require_login()
    check_csrf()

    rating_id = request.form.get("rating_id", type=int)
    rating = request.form.get("rating", type=int)

    if rating_id is None:
        abort(400)

    existing_rating = recipes.get_rating_by_id(rating_id)

    if not existing_rating:
        abort(404)

    user_id = session["user_id"]

    if existing_rating[1] != user_id:
        abort(403)

    recipe_id = existing_rating[0]

    if rating is None:
        session["message"] = "Rating is required."
        session["message_type"] = "error"
        return redirect("/recipe/" + str(recipe_id))

    if not 1 <= rating <= 5:
        abort(400)

    recipes.update_rating(rating_id, user_id, rating)

    session["message"] = "Rating updated successfully."
    session["message_type"] = "success"

    return redirect("/recipe/" + str(recipe_id))


@app.route("/remove_rating", methods=["POST"])
def remove_rating():
    """Removes recipe rating. Checks user is logged in, verifies ownership, and removes it."""
    require_login()
    check_csrf()

    rating_id = request.form.get("rating_id", type=int)

    if rating_id is None:
        abort(400)

    user_id = session["user_id"]

    existing_rating = recipes.get_rating_by_id(rating_id)

    if not existing_rating:
        abort(404)

    if existing_rating[1] != user_id:
        abort(403)

    recipe_id = existing_rating[0]

    recipes.remove_rating(rating_id, user_id)

    return redirect("/recipe/" + str(recipe_id))

@app.route("/upload_image/<int:recipe_id>", methods=["POST"])
def upload_image(recipe_id):
    """Checks user can upload image to specific recipe and if image file has been chosen."""
    require_login()
    check_csrf()

    recipe = recipes.get_recipe(recipe_id)
    if not recipe:
        abort(404)

    if recipe["user_id"] != session["user_id"]:
        abort(403)

    uploaded_file = request.files.get("image")

    if uploaded_file is None or not uploaded_file.filename:
        session["message"] = "Please select a PNG image."
        session["message_type"] = "error"
        return redirect("/recipe/" + str(recipe_id))

    image_data = uploaded_file.stream.read(MAX_IMAGE_SIZE + 1)

    if not is_valid_png(image_data):
        session["message"] = "Invalid PNG image or image exceeds 5 MB."
        session["message_type"] = "error"
        return redirect("/recipe/" + str(recipe_id))

    recipes.save_image(recipe_id, image_data)

    session["message"] = "Image uploaded successfully!"
    session["message_type"] = "success"

    return redirect("/recipe/" + str(recipe_id))


@app.route("/remove_image/<int:recipe_id>", methods=["GET", "POST"])
def remove_image(recipe_id):
    """Handles removing an image from a specific recipe if the user owns the recipe."""
    require_login()

    recipe = recipes.get_recipe(recipe_id)

    if not recipe:
        abort(404)

    if recipe["user_id"] != session.get("user_id"):
        abort(403)

    if request.method == "POST":
        check_csrf()

        if request.form.get("remove") == "Remove":
            recipes.remove_image(recipe_id)

            session["message"] = "Recipe image removed successfully!"
            session["message_type"] = "success"

        return redirect("/recipe/" + str(recipe_id))

    return render_template("remove_image.html", recipe=recipe)


@app.route("/recipe_image/<int:recipe_id>")
def recipe_image(recipe_id):
    """Displays image linked to a specific recipe."""
    recipe = recipes.get_recipe(recipe_id)

    if not recipe or recipe["image"] is None:
        abort(404)

    return recipe["image"], 200, {"Content-Type": "image/png"}
