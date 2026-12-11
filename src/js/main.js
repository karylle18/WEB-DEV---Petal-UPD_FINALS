const $ = (id) => document.getElementById(id);
const token = sessionStorage.getItem("petal_token");
const page = document.body.dataset.page;

function message(text) {
  $("message").textContent = text;
}

function esc(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

async function api(path, method = "GET", body = null) {
  const options = { method: method, headers: { "Content-Type": "application/json" } };
  if (token) options.headers["Authorization"] = "Bearer " + token;
  if (body) options.body = JSON.stringify(body);

  const response = await fetch(path, options);
  const data = await response.json();

  if (response.status === 401 && token) {
    sessionStorage.removeItem("petal_token");
    location.href = "login.html";
  }
  return { ok: response.ok, data: data };
}

if (document.body.dataset.private && !token) location.href = "login.html";
if (document.body.dataset.guest && token) location.href = "feed.html";

if ($("logoutBtn")) {
  $("logoutBtn").addEventListener("click", () => {
    sessionStorage.removeItem("petal_token");
    location.href = "login.html";
  });
}

if ($("signupForm")) {
  $("signupForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const result = await api("/signup", "POST", {
      name: $("name").value,
      username: $("username").value,
      password: $("password").value,
    });

    if (!result.ok) return message(result.data.detail);
    sessionStorage.setItem("petal_token", result.data.token);
    location.href = "feed.html";
  });
}

if ($("loginForm")) {
  $("loginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const result = await api("/login", "POST", {
      username: $("username").value,
      password: $("password").value,
    });

    if (!result.ok) return message(result.data.detail);
    sessionStorage.setItem("petal_token", result.data.token);
    location.href = "feed.html";
  });
}

function timeLeft(post) {
  if (!post.expires) return "stays until deleted";
  const minutes = Math.ceil((post.expires - Date.now()) / 60000);
  return minutes >= 60 ? "fades in " + Math.ceil(minutes / 60) + " h" : "fades in " + minutes + " min";
}

async function showFeed(me) {
  const result = await api("/posts");
  const posts = result.data;
  $("feed").innerHTML = posts.length ? "" : "<div class='card'>No petals yet. Plant the first one above.</div>";

  posts.forEach((p) => {
    const canDelete = p.author === me.username || me.role === "admin";
    $("feed").innerHTML += `
      <article class="card">
        <div class="post-head">
          <div class="avatar">${esc(p.name[0].toUpperCase())}</div>
          <div>
            <strong>${esc(p.name)}</strong> <span class="small">@${esc(p.author)}</span><br>
            <span class="small">${timeLeft(p)}</span>
          </div>
        </div>
        <p>${esc(p.text)}</p>
        <button class="btn btn-light" data-id="${p.id}" data-action="like">${p.liked ? "&#128151;" : "&#129293;"} ${p.likes}</button>
        ${canDelete ? `<button class="btn btn-light" data-id="${p.id}" data-action="delete">Delete</button>` : ""}
      </article>`;
  });
}

async function startFeed() {
  const me = (await api("/me")).data;
  showFeed(me);

  const prompt = new URLSearchParams(location.search).get("prompt");
  if (prompt) $("postText").value = prompt + " ";

  $("postForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const result = await api("/posts", "POST", {
      text: $("postText").value,
      hours: Number($("postLife").value),
    });

    if (!result.ok) return alert(result.data.detail);
    $("postText").value = "";
    showFeed(me);
  });

  $("feed").addEventListener("click", async (e) => {
    const id = e.target.dataset.id;
    if (!id) return;

    if (e.target.dataset.action === "delete") await api("/posts/" + id, "DELETE");
    if (e.target.dataset.action === "like") await api("/posts/" + id + "/like", "POST");
    showFeed(me);
  });
}

async function showProfile() {
  const me = (await api("/me")).data;
  const posts = (await api("/posts")).data;

  $("avatar").textContent = me.name[0].toUpperCase();
  $("profileName").textContent = me.name;
  $("profileUser").textContent = "@" + me.username;
  $("profileBio").textContent = me.bio || "No bio yet.";
  $("postCount").textContent = posts.filter((p) => p.author === me.username).length;
  $("editName").value = me.name;
  $("editBio").value = me.bio;
}

function startProfile() {
  showProfile();

  $("editForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const result = await api("/me", "PUT", {
      name: $("editName").value,
      bio: $("editBio").value,
    });

    if (!result.ok) return message(result.data.detail);
    showProfile();
    message("Saved!");
  });
}

async function startSettings() {
  const result = await api("/me/data");
  const text = JSON.stringify(result.data, null, 2);
  $("dataView").textContent = text;

  $("downloadBtn").addEventListener("click", () => {
    const file = new Blob([text], { type: "application/json" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = "my-petal-data.json";
    link.click();
  });

  $("deleteBtn").addEventListener("click", async () => {
    if (!confirm("Delete your account and all your posts? This cannot be undone.")) return;
    await api("/me", "DELETE");
    sessionStorage.removeItem("petal_token");
    location.href = "../index.html";
  });
}

const prompts = [
  "The last movie that stayed in my head was...",
  "A book I think everyone should read is...",
  "Something small that made me smile today:",
  "A skill I want to learn this year is...",
  "One thing I would tell my younger self:",
  "My favorite way to be creative is...",
  "A perspective that changed my mind:",
];

function newPrompt() {
  const text = prompts[Math.floor(Math.random() * prompts.length)];
  $("promptText").textContent = text;
  $("promptLink").href = "feed.html?prompt=" + encodeURIComponent(text);
}

async function startExplore() {
  newPrompt();
  $("newPromptBtn").addEventListener("click", newPrompt);

  const users = (await api("/users")).data;
  $("members").innerHTML = users.map((u) => `
    <div class="post-head">
      <div class="avatar">${esc(u.name[0].toUpperCase())}</div>
      <div><strong>${esc(u.name)}</strong> <span class="small">@${esc(u.username)}</span><br>
      <span class="small">${esc(u.bio || "No bio yet.")}</span></div>
    </div>`).join("");
}

if (token && page === "feed") startFeed();
if (token && page === "profile") startProfile();
if (token && page === "settings") startSettings();
if (token && page === "explore") startExplore();