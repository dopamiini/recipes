# Overall comments
This appears to be an older project from a previous version of the course, based on the GitHub commits from nine months ago. The project uses Flask-WTF 1.2.2 and WTForms 3.2.1, which are third-party Flask extensions. The current technical requirements state: *"Flaskin lisäksi käytössä ei muita erikseen asennettavia Python-kirjastoja"*. Thus, the project does not currently meet this requirement.

Overall, a good and well-structured implementation. The application has a decent user interface. The GitHub pages look neat and give a positive first impression. The README is well written and provides sufficient information. The setup instructions work as intended. A minor omission being that Windows-specific instructions aren't provided. Windows users need to initialize the database using `Get-Content schema.sql | sqlite3 database.db`. The application launches without problems. The project achieves a Pylint score of 8.15/10, with no major issues. The application was intuitive and easy to use. Testing did not reveal any serious usability issues or errors. The main functional requirements appear to have been implemented and work as documented. The minor issues encountered during testing and code-review are described below.

Minor usability issues include:

- The "Etusivu" link is somewhat redundant, since the "KURA" text also links to the main page.
- Submitting an empty search query does not return any results. Ideally, an empty query should display all available results.
- When registering a new user, submitting mismatched passwords refreshes the page without retaining the entered username.

# Issues with the code

Overall, the code is relatively well written and structured. There aren't many observable major issues. The application seems to handle most security concerns. It implements CSRF protection, uses parameterized SQL queries, hashes passwords, and includes XSS protection and server-side input validation. The database seems functional. However, there were a few minor validation and access-control issues, and minor sql issues.

## Empty usernames in registration

In `app.py` (line 229 in the `\create` route), the username validation uses the regular expression:

```python
if not re.match("^[a-zA-Z0-9_]*$", username):
```

The `*` quantifier allows an empty username to pass validation. The following request can be executed in the Chrome Developer Console:

```javascript
const token = document.querySelector('input[name="csrf_token"]').value;
fetch("/create", {
    method: "POST",
    headers: {"Content-Type": "application/x-www-form-urlencoded"},
    body: new URLSearchParams({
        csrf_token: token,
        username: "",
        password1: "test",
        password2: "test"
    })
}).then(response => response.text())
  .then(result => console.log(result));
```

A simple fix would be to replace `*` with `+`.

## Incomplete input validation

In `app.py`(lines 270+ in `/new_review` and 344+ in `/update_review`), explicit validation could be added to the routes in the review form for input fields: `difficulty`, `workload`, and `rating`. Although the database schema already enforces these constraints with checks, validating inputs would prevent unnecessary server requests. Same issue in `app.py`for the course form with (lines 116+ in `/create_course` and lines 149+ in `/update_course`).

## Missing review existence validation

The `/review/<int:review_id>/comment` route does not verify that the requested review exists before processing the comment. Submitting a POST request with a nonexistent review ID results in an HTTP 500 error. Adding an existence check would allow the application to return a 404 response instead.

## Missing NOT NULL constraints

In `schema.sql`, the database schema could benefit from `NOT NULL` constraints for fields that should always contain a value. For example, the `username` and `password_hash` columns in the `users` table should probably be `NOT NULL`. This provides an additional layer of data integrity by preventing insertion of records, if the application-level validation is bypassed.

## Potential division by zero

The database schema allows course credits to be zero. In `users.py`, the average grade calculation can cause division by zero:
```javascript
(SUM(grade * credits) OVER() * 1.0 / SUM(credits) OVER()) as grade_avg
```
This is easily fixed using `NULLIF`. 