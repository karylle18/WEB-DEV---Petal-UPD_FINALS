The FastAPI backend of Petal. It stores accounts and posts in a SQLite database (`backend/petal.db`) and also serves the website pages.

## How to run
1. Open a terminal in the main Petal folder (the one that has `index.html`).
2. Install the packages (only once):
   `py -m pip install -r backend/requirements.txt`
3. Start the server:
   `py -m uvicorn main:app --reload --app-dir backend`
4. Open the website at http://127.0.0.1:8000
5. Open the API documentation at http://127.0.0.1:8000/docs

## Files
| File | What it does |
|---|---|
| `database.py` | Connects to the SQLite database and creates the tables |
| `models.py` | The tables (User, Post, Like) and the shapes of the data the API receives |
| `auth.py` | Password hashing, token making, and the checks for "logged in" and "admin" |
| `main.py` | All the routes (the API) |
| `requirements.txt` | The packages to install |

## Authentication (who are you?)
- Passwords are hashed with bcrypt before saving. The real password is never stored.
- `/signup` and `/login` give back a token (JWT) that lasts 2 hours.
- Every other route needs the header `Authorization: Bearer <token>`. Without a valid token the API answers `401`.
- The website keeps the token in `sessionStorage`, so closing the tab logs you out.

## Authorization (what are you allowed to do?)
- `user` role: can read the feed, write posts, like posts, edit their profile, and delete only their own posts.
- `admin` role: everything a user can do, plus delete any post and use the `/admin` routes. The first account created becomes the admin.
- A user who tries to delete someone else's post, or use an admin route, gets `403`.

## Routes
| Method | Route | Who can use it | What it does |
|---|---|---|---|
| POST | `/signup` | Anyone | Create an account, returns a token |
| POST | `/login` | Anyone | Log in, returns a token |
| GET | `/me` | Logged in | See my profile |
| PUT | `/me` | Logged in | Edit my name and bio |
| GET | `/me/data` | Logged in | See all data stored about me |
| DELETE | `/me` | Logged in | Delete my account and my posts |
| GET | `/users` | Logged in | List everyone on Petal |
| GET | `/posts` | Logged in | Get the feed (expired posts are removed first) |
| POST | `/posts` | Logged in | Write a post (`text`, and `hours` before it fades, 0 = never) |
| POST | `/posts/{post_id}/like` | Logged in | Like or unlike a post |
| DELETE | `/posts/{post_id}` | Owner or admin | Delete a post |
| GET | `/admin/users` | Admin only | List all accounts with roles |
| DELETE | `/admin/users/{username}` | Admin only | Delete any account |

## Try it in /docs
1. Open `/docs`, run `POST /login`, and copy the token from the answer.
2. Click the **Authorize** button at the top, paste the token, and click Authorize.
3. Now the lock icons are closed and you can try the other routes.

## Status codes used
`200` success, `400` bad input, `401` not logged in or bad token, `403` not allowed, `404` not found.

## :)
