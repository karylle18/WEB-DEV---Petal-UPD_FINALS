import time
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select
from database import create_tables, get_session
from models import User, Post, Like, SignupData, LoginData, PostData, ProfileData
from auth import hash_password, check_password, make_token, get_current_user, admin_only

app = FastAPI(
    title="Petal API",
    description="The backend of Petal, a privacy-focused social media. Sign up or log in to get a token, then click Authorize and paste the token to try the protected routes.",
)

create_tables()


def erase_post(session, post):
    likes = session.exec(select(Like).where(Like.post_id == post.id)).all()
    for like in likes:
        session.delete(like)
    session.delete(post)


def erase_user(session, user):
    posts = session.exec(select(Post).where(Post.author == user.username)).all()
    for post in posts:
        erase_post(session, post)
    likes = session.exec(select(Like).where(Like.username == user.username)).all()
    for like in likes:
        session.delete(like)
    session.delete(user)


def remove_expired(session):
    posts = session.exec(select(Post)).all()
    for post in posts:
        if post.expires is not None and post.expires < time.time() * 1000:
            erase_post(session, post)
    session.commit()


@app.post("/signup", tags=["Accounts"], summary="Create an account")
def signup(data: SignupData, session: Session = Depends(get_session)):
    username = data.username.strip().lower()

    if len(data.password) < 8 or len(data.password) > 50:
        raise HTTPException(status_code=400, detail="Password must be 8 to 50 characters")

    taken = session.exec(select(User).where(User.username == username)).first()
    if taken:
        raise HTTPException(status_code=400, detail="That username is taken")

    role = "user"
    if session.exec(select(User)).first() is None:
        role = "admin"

    user = User(
        username=username,
        name=data.name.strip(),
        password_hash=hash_password(data.password),
        role=role,
    )
    session.add(user)
    session.commit()
    return {"token": make_token(username)}


@app.post("/login", tags=["Accounts"], summary="Log in and get a token")
def login(data: LoginData, session: Session = Depends(get_session)):
    username = data.username.strip().lower()
    user = session.exec(select(User).where(User.username == username)).first()

    if user is None or not check_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Wrong username or password")

    return {"token": make_token(username)}


@app.get("/me", tags=["Accounts"], summary="Get my profile")
def get_me(user: User = Depends(get_current_user)):
    return {
        "username": user.username,
        "name": user.name,
        "bio": user.bio,
        "role": user.role,
    }


@app.put("/me", tags=["Accounts"], summary="Edit my name and bio")
def update_me(
    data: ProfileData,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    user.name = data.name.strip()
    user.bio = data.bio.strip()
    session.add(user)
    session.commit()
    return {"message": "Profile updated"}


@app.get("/me/data", tags=["Accounts"], summary="See all the data stored about me")
def get_my_data(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    posts = session.exec(select(Post).where(Post.author == user.username)).all()
    return {
        "account": {
            "username": user.username,
            "name": user.name,
            "bio": user.bio,
            "role": user.role,
        },
        "posts": posts,
    }


@app.delete("/me", tags=["Accounts"], summary="Delete my account and everything I posted")
def delete_me(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    erase_user(session, user)
    session.commit()
    return {"message": "Account deleted"}


@app.get("/users", tags=["Accounts"], summary="List everyone on Petal")
def get_users(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    users = session.exec(select(User)).all()
    return [{"username": u.username, "name": u.name, "bio": u.bio} for u in users]


@app.get("/posts", tags=["Posts"], summary="Get the feed")
def get_posts(
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    remove_expired(session)
    posts = session.exec(select(Post).order_by(Post.id.desc())).all()
    result = []

    for post in posts:
        author = session.exec(select(User).where(User.username == post.author)).first()
        likes = session.exec(select(Like).where(Like.post_id == post.id)).all()
        usernames = [like.username for like in likes]
        result.append({
            "id": post.id,
            "author": post.author,
            "name": author.name,
            "text": post.text,
            "expires": post.expires,
            "likes": len(likes),
            "liked": user.username in usernames,
        })

    return result


@app.post("/posts", tags=["Posts"], summary="Write a post")
def create_post(
    data: PostData,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    text = data.text.strip()
    if text == "" or len(text) > 280:
        raise HTTPException(status_code=400, detail="A post must be 1 to 280 characters")

    expires = None
    if data.hours > 0:
        expires = time.time() * 1000 + data.hours * 3600000

    post = Post(author=user.username, text=text, expires=expires)
    session.add(post)
    session.commit()
    return {"message": "Post created"}


@app.post("/posts/{post_id}/like", tags=["Posts"], summary="Like or unlike a post")
def like_post(
    post_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    post = session.get(Post, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    like = session.exec(
        select(Like).where(Like.post_id == post_id).where(Like.username == user.username)
    ).first()

    if like:
        session.delete(like)
    else:
        session.add(Like(post_id=post_id, username=user.username))

    session.commit()
    return {"message": "Like updated"}


@app.delete("/posts/{post_id}", tags=["Posts"], summary="Delete a post (owner or admin)")
def delete_post(
    post_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    post = session.get(Post, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")

    if post.author != user.username and user.role != "admin":
        raise HTTPException(status_code=403, detail="You can only delete your own posts")

    erase_post(session, post)
    session.commit()
    return {"message": "Post deleted"}


@app.get("/admin/users", tags=["Admin"], summary="List all accounts with their roles")
def admin_list_users(
    admin: User = Depends(admin_only),
    session: Session = Depends(get_session),
):
    users = session.exec(select(User)).all()
    return [{"username": u.username, "name": u.name, "role": u.role} for u in users]


@app.delete("/admin/users/{username}", tags=["Admin"], summary="Delete any account")
def admin_delete_user(
    username: str,
    admin: User = Depends(admin_only),
    session: Session = Depends(get_session),
):
    user = session.exec(select(User).where(User.username == username)).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if user.username == admin.username:
        raise HTTPException(status_code=400, detail="Use DELETE /me to delete your own account")

    erase_user(session, user)
    session.commit()
    return {"message": "Account deleted"}


app.mount("/pages", StaticFiles(directory="pages"), name="pages")
app.mount("/src", StaticFiles(directory="src"), name="src")
app.mount("/assets", StaticFiles(directory="assets"), name="assets")


@app.get("/", include_in_schema=False)
@app.get("/index.html", include_in_schema=False)
def home():
    return FileResponse("index.html")
