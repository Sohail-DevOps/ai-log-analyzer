# AI Log Analyzer

Paste an error log and get a plain-English explanation and fix, powered by the Gemini AI API.

![CI-CD](https://github.com/Sohail-DevOps/ai-log-analyzer/actions/workflows/ci.yml/badge.svg)

**Live demo:** (https://ai-log-analyzer-9iep.onrender.com)

> The demo runs on a free hosting plan. If nobody has visited for 15 minutes, the app goes to sleep, so the **first load can take up to a minute**. Please wait and do not refresh.

![App screenshot](docs/app.png)

---

## Table of contents

1. [What this project shows](#1-what-this-project-shows)
2. [How it works (big picture)](#2-how-it-works-big-picture)
3. [Tech stack](#3-tech-stack)
4. [Project structure](#4-project-structure)
5. [Prerequisites](#5-prerequisites)
6. [Step 1: Get a free Gemini API key](#step-1-get-a-free-gemini-api-key)
7. [Step 2: Create the app files](#step-2-create-the-app-files)
8. [Step 3: Run it with Docker on your PC](#step-3-run-it-with-docker-on-your-pc)
9. [Step 4: Run the automatic test](#step-4-run-the-automatic-test)
10. [Step 5: Put the project on GitHub](#step-5-put-the-project-on-github)
11. [Step 6: Add the CI/CD pipeline (GitHub Actions)](#step-6-add-the-cicd-pipeline-github-actions)
12. [Step 7: Check the image on Docker Hub](#step-7-check-the-image-on-docker-hub)
13. [Step 8: Deploy for free on Render](#step-8-deploy-for-free-on-render)
14. [Step 9: Let the pipeline control the deploy](#step-9-let-the-pipeline-control-the-deploy)
15. [Step 10: Add the AI code reviewer](#step-10-add-the-ai-code-reviewer)
16. [Step 11: Test the AI reviewer](#step-11-test-the-ai-reviewer)
17. [Troubleshooting (real errors and fixes)](#troubleshooting-real-errors-and-fixes)
18. [Cost](#cost)
19. [Security notes](#security-notes)
20. [Limits of the AI reviewer](#limits-of-the-ai-reviewer)
21. [What I learned](#what-i-learned)
22. [Author](#author)

---

## 1. What this project shows

| Skill | How it is used here |
|---|---|
| Python / Flask | A small web app with a page, a health check and an AI endpoint |
| AI API | The app sends your log to the Gemini API and shows the answer |
| Docker | The app is packed into a container image that runs the same everywhere |
| GitHub | All code lives in a repository, and every change is tracked |
| CI/CD (GitHub Actions) | Four automatic stages: test, build, push, deploy |
| Docker Hub | The tested image is stored in a public registry |
| Cloud deploy (Render) | The app is live on the internet for free |
| AI agent | Every pull request is reviewed automatically by an AI |
| Secrets handling | Keys are never written in code, only stored as secrets |

---

## 2. How it works (big picture)

Think of a restaurant:

- **GitHub** is the recipe book (the code).
- **Docker** is the sealed lunchbox (the app, packed so it works anywhere).
- **GitHub Actions** is the kitchen robot (tests, packs and delivers automatically).
- **Render** is the shop window (the public website).
- **The AI reviewer** is a helper that reads every change before it is accepted.

```mermaid
flowchart LR
    A[Developer pushes code] --> B[GitHub repository]
    B --> C[1. TEST pytest]
    C --> D[2. BUILD Docker image]
    D --> E[3. PUSH to Docker Hub]
    E --> F[4. DEPLOY Render]
    F --> G[Live website]
    B -. pull request .-> H[AI reviewer with Gemini]
    H -. posts comment .-> B
```

The four pipeline stages run in order. If one stage fails, the next one does not run, so broken code never goes live.

![Pipeline screenshot](docs/pipeline.png)

---

## 3. Tech stack

- Python 3.12, Flask, Gunicorn, Requests, Pytest
- Docker
- GitHub and GitHub Actions
- Docker Hub
- Render (free plan)
- Google Gemini API (free tier)

---

## 4. Project structure

```
ai-log-analyzer/
├── app.py                          # The Flask web app
├── requirements.txt                # Python packages (exact versions)
├── Dockerfile                      # Recipe for the Docker image
├── .dockerignore                   # Files Docker must not copy
├── .gitignore                      # Files Git must not upload
├── .env                            # Local secrets (NEVER uploaded)
├── test_app.py                     # Automatic test
├── scripts/
│   └── ai_review.py                # Script used by the AI reviewer
├── docs/                           # Screenshots for this README
│   ├── app.png
│   ├── pipeline.png
│   └── ai-review.png
├── .github/
│   └── workflows/
│       ├── ci.yml                  # Test, build, push, deploy pipeline
│       └── ai-review.yml           # AI code review on pull requests
└── README.md
```

---

## 5. Prerequisites

You need these installed or created before starting:

| Tool | Why | Check it works |
|---|---|---|
| Git | Save and upload code | `git --version` |
| Docker | Build and run the container | `docker --version` |
| Python 3.12 (optional) | Only for running tests outside Docker | `python3 --version` |
| GitHub account | Store code and run the pipeline | Log in at github.com |
| Docker Hub account | Store the image | Log in at hub.docker.com |
| Render account | Host the app | Sign up with GitHub at render.com |
| Google account | Get the Gemini key | Open aistudio.google.com |

On Windows, I used **WSL (Ubuntu)** and ran every command in the Ubuntu terminal.

---

## Step 1: Get a free Gemini API key

1. Open **aistudio.google.com** and sign in with a Google account.
2. Click **Get API key**, then **Create API key**.
3. Copy the key and keep it private.

From now on, this README writes the key as `abc_your_gemini_key`. Replace it with your real key only on your own machine or in a secret store. **Never type a real key into a file that goes to GitHub.**

---

## Step 2: Create the app files

Create a project folder and move into it:

```bash
mkdir ai-log-analyzer
cd ai-log-analyzer
```

### 2.1 `requirements.txt`

Exact versions are pinned so Docker always downloads the same packages (this also avoids slow "version searching" and timeouts).

```
flask==3.1.0
requests==2.32.3
gunicorn==23.0.0
pytest==8.3.4
```

### 2.2 `app.py`

```python
import os
from html import escape

import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

PAGE = """
<h2>AI Log Analyzer</h2>
<form method="post" action="/analyze">
  <textarea name="log" rows="10" cols="70" placeholder="Paste error log here"></textarea><br>
  <button>Analyze</button>
</form>
"""


@app.route("/")
def home():
    return render_template_string(PAGE)


@app.route("/health")
def health():
    return jsonify(status="ok")


@app.route("/analyze", methods=["POST"])
def analyze():
    log = request.form.get("log", "")[:4000]
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return "AI key not set", 500

    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + model + ":generateContent?key=" + key
    )
    body = {
        "contents": [
            {
                "parts": [
                    {
                        "text": "You are a DevOps engineer. Explain the cause "
                                "and fix of this log in simple words:\n" + log
                    }
                ]
            }
        ]
    }

    try:
        r = requests.post(url, json=body, timeout=60)
        data = r.json()
        if "candidates" not in data:
            return f"<pre>Gemini error ({r.status_code}):\n{escape(str(data))}</pre>", 502
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f"<pre>Request failed: {escape(str(e))}</pre>", 502

    return f"<pre style='white-space:pre-wrap'>{escape(text)}</pre><a href='/'>Back</a>"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
```

What the important parts do:

- `/` shows the page with the text box.
- `/health` returns `{"status":"ok"}`. Tests and hosting platforms use it to check the app is alive.
- `/analyze` sends the log to Gemini and shows the answer.
- The key and model name come from **environment variables**, so no secret is written in the code.
- `escape(...)` turns dangerous text such as `<script>` into harmless text, so the browser never runs it.
- If Gemini returns an error, the app shows the real reason instead of crashing.

### 2.3 `test_app.py`

```python
from app import app


def test_health():
    client = app.test_client()
    assert client.get("/health").json["status"] == "ok"
```

### 2.4 `Dockerfile`

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=100 --retries=10 -r requirements.txt
COPY . .
CMD ["sh", "-c", "gunicorn -b 0.0.0.0:${PORT:-5000} app:app"]
```

Line by line:

| Line | Meaning |
|---|---|
| `FROM python:3.12-slim` | Start from a small ready-made Python image |
| `WORKDIR /app` | Work inside the folder `/app` in the container |
| `COPY requirements.txt .` | Copy the package list first (makes rebuilds faster) |
| `RUN pip install ...` | Install packages. Longer timeout and more retries help on slow internet |
| `COPY . .` | Copy the rest of the code |
| `CMD [...]` | Start the app with Gunicorn. `${PORT:-5000}` uses the hosting platform's port, or 5000 locally |

### 2.5 `.dockerignore`

Keeps secrets and junk out of the image:

```
.git
__pycache__
*.pyc
.env
```

### 2.6 `.gitignore`

Keeps secrets and junk out of GitHub:

```
.env
__pycache__/
*.pyc
diff.txt
```

### 2.7 `.env` (local secrets, never uploaded)

```
GEMINI_API_KEY=abc_your_gemini_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Rules for this file: no spaces around `=`, no quotes, one variable per line. The variable names must match exactly what `app.py` reads.

Google renames models every few months. If you get a "model not found" error, read the error text: it names the current model to use. Put that name in `GEMINI_MODEL`.

---

## Step 3: Run it with Docker on your PC

### 3.1 Build the image

```bash
docker build -t log-analyzer .
```

- `docker build` packs your app into an image.
- `-t log-analyzer` gives the image a name.
- The final `.` means "use the Dockerfile in this folder".

The first build takes a few minutes. Later builds are much faster because Docker remembers finished steps.

### 3.2 Run the container

```bash
docker run -p 5000:5000 --env-file .env log-analyzer
```

- `-p 5000:5000` connects door 5000 of the container to door 5000 of your PC.
- `--env-file .env` hands the secrets from `.env` to the app privately.

### 3.3 Test in the browser

Open `http://localhost:5000` and paste this sample log:

```
ERROR: connect ECONNREFUSED 127.0.0.1:5432
database connection failed: could not connect to server
```

Click **Analyze**. You should get a plain-English explanation. Also check `http://localhost:5000/health`, which should show `{"status":"ok"}`.

Stop the app with **Ctrl + C**.

**Important:** your code is copied into the image when it is built. After you change `app.py`, run `docker build` again before `docker run`.

---

## Step 4: Run the automatic test

Using Docker (no Python setup needed):

```bash
docker run --rm log-analyzer python -m pytest
```

Or with Python directly:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pytest
```

Expected result: `1 passed`.

---

## Step 5: Put the project on GitHub

### 5.1 Create the repository

1. On github.com click **New repository**.
2. Name: `ai-log-analyzer`. Choose **Public**.
3. Leave "Add a README" **unchecked** (the project already has one).
4. Click **Create repository**.

### 5.2 Check that secrets are protected

```bash
cat .gitignore
cat .dockerignore
```

Both must contain `.env`.

### 5.3 Create a Personal Access Token

GitHub no longer accepts your account password for Git. Use a token instead (like a temporary key card).

1. GitHub, then your profile picture, then **Settings**.
2. **Developer settings**, then **Personal access tokens**, then **Tokens (classic)**.
3. **Generate new token (classic)**.
4. Name: `wsl-git`. Choose an expiry (30 or 90 days).
5. Tick **repo** and **workflow**.
6. Click **Generate token** and copy it right away. It is shown only once.

In this README it is written as `abc_your_github_token`.

### 5.4 Push the code

```bash
git init
git add .
git status
```

Check that `.env` is **not** in the list. Then:

```bash
git commit -m "AI Log Analyzer with Flask, Docker and Gemini"
git branch -M main
git remote add origin https://github.com/Sohail-DevOps/ai-log-analyzer.git
git push -u origin main
```

When Git asks:

- **Username:** your GitHub username
- **Password:** paste the token (the terminal shows nothing while you paste, which is normal)

### 5.5 If GitHub already has a commit that your PC does not have

You may see `rejected ... (fetch first)`. Bring GitHub's copy in, then push again:

```bash
git pull origin main --rebase --allow-unrelated-histories
git ls-files
git push -u origin main
```

`git ls-files` lists the files Git tracks. Confirm that `.env` is not in the list.

### 5.6 Check the result

Refresh the repository page. You should see your files and no `.env`.

---

## Step 6: Add the CI/CD pipeline (GitHub Actions)

### 6.1 Add the secrets

In your repository: **Settings**, then **Secrets and variables**, then **Actions**, then **New repository secret**. Add:

| Secret name | What to put in it |
|---|---|
| `DOCKERHUB_USERNAME` | `abc_dockerhub_user` (your Docker Hub username) |
| `DOCKERHUB_TOKEN` | `abc_dockerhub_token` (create at hub.docker.com, Account Settings, Security, New Access Token) |
| `GEMINI_API_KEY` | `abc_your_gemini_key` (used by the AI reviewer) |
| `RENDER_DEPLOY_HOOK` | `abc_render_deploy_hook_url` (added in Step 9) |

Secrets are write-only: nobody can read them back later, and they are hidden in logs.

### 6.2 Create `.github/workflows/ci.yml`

```bash
mkdir -p .github/workflows
nano .github/workflows/ci.yml
```

Paste this. Use **spaces only**, never the Tab key.

```yaml
name: CI-CD

on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt
      - run: pytest

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: docker/build-push-action@v6
        with:
          context: .
          push: false
          tags: log-analyzer:latest
          outputs: type=docker,dest=/tmp/log-analyzer.tar
      - uses: actions/upload-artifact@v4
        with:
          name: log-analyzer-image
          path: /tmp/log-analyzer.tar
          retention-days: 1

  push:
    needs: build
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: log-analyzer-image
          path: /tmp
      - name: Load image
        run: docker load --input /tmp/log-analyzer.tar
      - uses: docker/login-action@v3
        with:
          username: ${{ secrets.DOCKERHUB_USERNAME }}
          password: ${{ secrets.DOCKERHUB_TOKEN }}
      - name: Tag and push image
        run: |
          docker tag log-analyzer:latest ${{ secrets.DOCKERHUB_USERNAME }}/log-analyzer:latest
          docker push ${{ secrets.DOCKERHUB_USERNAME }}/log-analyzer:latest

  deploy:
    needs: push
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - name: Trigger Render deploy
        run: curl -fsS -X POST "${{ secrets.RENDER_DEPLOY_HOOK }}"
```

### 6.3 What each stage does

| Stage | Job | Runs on pull requests? | Purpose |
|---|---|---|---|
| 1 | `test` | Yes | Runs `pytest`. A failure stops everything |
| 2 | `build` | Yes | Builds the Docker image to prove the Dockerfile works |
| 3 | `push` | No, only `main` | Sends the image to Docker Hub |
| 4 | `deploy` | No, only `main` | Tells Render to update the live site |

Why the `build` stage saves a `.tar` file: every job runs on its own fresh computer, like separate kitchens. The `build` kitchen cannot hand the image directly to the `push` kitchen, so it packs the image into a file (an "artifact") and the `push` stage unpacks it.

### 6.4 Push it and watch

```bash
git add .
git commit -m "Add CI/CD pipeline"
git push
```

Open the **Actions** tab. You should see four connected boxes. A green tick means success. A red cross means you should click it, open the failed step and read the error.

YAML is strict about spaces: the indentation decides which line belongs to which block.

---

## Step 7: Check the image on Docker Hub

1. Log in at hub.docker.com. Under **Repositories** you should see `log-analyzer`.
2. Open it and check the **Tags** tab for `latest`.

Prove that the image works from anywhere by pulling it from Docker Hub:

```bash
docker pull abc_dockerhub_user/log-analyzer:latest
docker run -p 5000:5000 --env-file .env abc_dockerhub_user/log-analyzer:latest
```

Replace `abc_dockerhub_user` with your real Docker Hub username (lowercase, no email address, no spaces). Open `http://localhost:5000` to test.

---

## Step 8: Deploy for free on Render

1. Go to **render.com** and sign up with GitHub. Allow it to see your repository.
2. Click **New +**, then **Web Service**.
3. Choose **Git Provider**, select GitHub, and pick `ai-log-analyzer`, then **Connect**.
4. Fill in the form:

| Field | Value |
|---|---|
| Name | `ai-log-analyzer` |
| Language | **Docker** |
| Branch | `main` |
| Region | The one closest to you |
| Instance Type | **Free** |

5. Leave Root Directory and the commands empty.
6. Under **Environment Variables**, add:

| Key | Value |
|---|---|
| `GEMINI_API_KEY` | `abc_your_gemini_key` |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` |

7. Click **Deploy Web Service** and wait for "Your service is live" (2 to 5 minutes).
8. Open your public link at the top left (it looks like `https://abc-your-app-name.onrender.com`) and test the analyzer.

---

## Step 9: Let the pipeline control the deploy

By default Render redeploys on every push, even if the tests fail. We want only tested code to go live.

1. In Render, open your service, then **Settings**.
2. Set **Auto-Deploy** to **Off**.
3. Scroll to **Deploy Hook** and copy the URL. Treat it like a password.
4. In GitHub, add it as the secret `RENDER_DEPLOY_HOOK` (see Step 6.1).
5. Push any small change to `main` and watch the `deploy` stage turn green and Render start a new deploy.

The full chain now works: **you push code, the tests run, the image is built and stored, and the live site updates by itself.**

---

## Step 10: Add the AI code reviewer

On every pull request, a robot copies only the changed lines, sends them to Gemini, and posts the AI's notes as a comment.

### 10.1 How it works (teacher analogy)

1. You hand in homework: this is the **pull request**.
2. A helper photocopies only the pages you changed: this is the **diff**.
3. The helper sends the photocopy to a smart reader: this is **Gemini**.
4. The reader's notes are pinned onto your homework: this is the **comment**.

### 10.2 Create `scripts/ai_review.py`

```bash
mkdir -p scripts
nano scripts/ai_review.py
```

```python
import os
import requests

diff = open("diff.txt").read()
if not diff.strip():
    print("No changes to review.")
    raise SystemExit(0)

model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
url = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    + model + ":generateContent?key=" + os.environ["GEMINI_API_KEY"]
)

prompt = (
    "You are a senior DevOps engineer reviewing a pull request. "
    "You only see the changed lines, not the whole file, so do not report "
    "missing imports. Look at this code diff and list, in simple words: "
    "bugs, security problems, and improvements. Keep it short and use "
    "bullet points.\n\n" + diff
)

try:
    r = requests.post(
        url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=60
    )
    data = r.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
except Exception as e:
    text = f"AI review could not run: {e}"

print("## AI Code Review\n\n" + text)
```

The prompt is the most important part. The AI does exactly what the instructions say, so changing one sentence changes the reviewer.

### 10.3 Create `.github/workflows/ai-review.yml`

```yaml
name: AI Code Review

on:
  pull_request:

permissions:
  contents: read
  pull-requests: write

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - run: pip install requests

      - name: Get the changes
        run: git diff origin/${{ github.base_ref }}...HEAD | head -c 8000 > diff.txt

      - name: Ask AI to review
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
        run: python scripts/ai_review.py > review.md

      - name: Post review as a comment
        env:
          GH_TOKEN: ${{ github.token }}
        run: gh pr comment ${{ github.event.number }} --body-file review.md
```

Line by line:

| Part | Meaning |
|---|---|
| `on: pull_request` | Start whenever a pull request is opened or updated |
| `permissions: pull-requests: write` | Allow the robot to write comments |
| `fetch-depth: 0` | Download the full history so versions can be compared |
| `git diff origin/main...HEAD` | List what changed compared to `main` |
| `head -c 8000` | Keep only the first 8000 characters so the AI message is not too big |
| `python scripts/ai_review.py > review.md` | Run the script and save its answer |
| `gh pr comment` | Pin the answer to the pull request |

### 10.4 Put both files on `main`

```bash
git add .
git commit -m "Add AI code reviewer"
git push
```

This push does not trigger the reviewer, because it only runs on pull requests.

---

## Step 11: Test the AI reviewer

Make a deliberate mistake on a separate branch so `main` and the live site stay safe.

### 11.1 Create a test branch

```bash
git checkout main
git pull
git checkout -b test-ai-review
```

### 11.2 Add a bad line

Open `app.py`, find this line inside `analyze()`:

```python
    key = os.environ.get("GEMINI_API_KEY")
```

and add a line under it (4 spaces at the start):

```python
    print("debug:", os.environ.get("GEMINI_API_KEY"))
```

Look at what the AI will see:

```bash
git diff
```

### 11.3 Push and open a pull request

```bash
git add app.py
git commit -m "Test AI review"
git push -u origin test-ai-review
```

On GitHub click **Compare & pull request**, check that the base branch is `main`, and click **Create pull request**.

### 11.4 Read the result

After about a minute, a comment titled **AI Code Review** appears. It should warn that printing the key leaks credentials into logs.

![AI review comment](docs/ai-test-review)

The `push` and `deploy` stages do not run on pull requests, so the live site stays safe.

### 11.5 Clean up (do not merge!)

1. On GitHub click **Close pull request**, then **Delete branch**.
2. On your PC:

```bash
git checkout main
git branch -D test-ai-review
git pull
grep -n "print" app.py
```

| Command | What it does |
|---|---|
| `git checkout main` | Go back to the real code |
| `git branch -D test-ai-review` | Delete the practice branch on your PC |
| `git pull` | Download the newest `main` |
| `grep -n "print" app.py` | Search for the word `print`. Printing nothing means the bad line is gone |

### 11.6 More experiments

| Mistake to add on a new branch | What to watch for |
|---|---|
| `password = "abc123"` hard-coded in `app.py` | Does the AI warn about a hard-coded password? |
| Remove the `try/except` around the Gemini call | Does it say errors will crash the app? |
| A harmless comment line | Does it stay quiet or invent problems? |

---

## Troubleshooting (real errors and fixes)

| Error | What it means | Fix |
|---|---|---|
| `"/requirements.txt": not found` during `docker build` | The file is not in the folder | Create it in the same folder as the Dockerfile |
| `ReadTimeoutError ... files.pythonhosted.org` | Slow internet while downloading packages | Pin versions, keep the longer timeout in the Dockerfile, or try `docker build --network=host -t log-analyzer .` |
| Page shows `Internal Server Error` | The app crashed while calling Gemini | Use the safer `analyze()` code from Step 2.2 and read the message it shows |
| `Gemini error (404) ... model ... no longer available` | The model name is old | Set `GEMINI_MODEL` to the model named in the error |
| `AI key not set` | The app cannot see the key | Check `.env` spelling, use `--env-file .env`, run from the folder that contains `.env` |
| `fatal: not a git repository` | Git was not started here | Run `git init` |
| `warning: adding embedded git repository` | A folder inside the project has its own `.git` | `git rm --cached folder_name`, then delete that folder |
| `src refspec main does not match any` | Your branch is called `master` | `git branch -M main` |
| `Invalid username or token` | GitHub does not accept passwords | Use a Personal Access Token as the password |
| `403 Permission denied` | The token lacks write permission | Create a classic token with **repo** and **workflow** ticked |
| `rejected ... (fetch first)` | GitHub has a commit your PC lacks | `git pull origin main --rebase --allow-unrelated-histories`, then push |
| `pull access denied` on `docker pull` | Wrong Docker Hub username in the image name | Use your real, lowercase Docker Hub username |
| `port is already allocated` | Something is already using port 5000 | Stop the old container with `docker ps` then `docker stop CONTAINER_ID` |
| Workflow shows only part of the stages | YAML indentation is wrong | Align `- name:` and `- uses:` lines, use spaces, never Tab |
| `Resource not accessible by integration` | The robot may not write comments | Repo **Settings**, **Actions**, **General**, **Workflow permissions**, choose **Read and write**, save, re-run |
| Deploy step fails with a `curl` error | The deploy hook secret is empty or wrong | Copy the Deploy Hook from Render again into `RENDER_DEPLOY_HOOK` |

---

## Cost

| Item | Cost |
|---|---|
| GitHub repository and GitHub Actions (public repository) | Free |
| Docker Hub (public image) | Free |
| Gemini API | Free tier with daily limits (check Google AI Studio) |
| Render web service (Free plan) | $0 |

About the Render free plan (check Render's pricing page, because plans change):

- Each workspace gets 750 free instance hours per month. One service fits inside that.
- A free service sleeps after 15 minutes without visitors and wakes in about a minute.
- A sleeping service does not use free hours.
- If the hours run out, free services are paused until the next month. There is no charge.
- Do not use "keep-alive" pings, because they use up the free hours.

---

## Security notes

- Secrets live only in `.env` (local), GitHub Secrets (pipeline) and Render environment variables (hosting). They are never written in code.
- `.env` is listed in both `.gitignore` and `.dockerignore`.
- The app escapes all text before showing it, so pasted logs cannot run code in the browser.
- If a key is ever uploaded by mistake, delete it at once and create a new one. Bots find leaked keys within minutes.
- Anyone with the live link can use the analyzer and use up the free AI quota, so do not attach a billing card to the Gemini key.

---

## Limits of the AI reviewer

It is a simple, one-step AI agent: it reacts to an event, reads the change, and posts a comment. It does not plan or fix code.

- It can be **wrong**. In one test it claimed an import was missing when it was not.
- It sees **only the changed lines**, not the whole project.
- Answers can **differ each time** for the same code.
- The serious, obvious findings (such as a printed secret) were caught every time in my tests.

I treat its comments as a second pair of eyes, not a final judge.

---

## What I learned

- How a pipeline stops bad code before it reaches users
- How Docker makes an app run the same everywhere
- Why secrets must never be written in code
- How to read error messages and fix them step by step
- How AI tools can help in a pipeline, and where they can be wrong
- How to run a real project entirely on free tiers

---

## Author

**Sohail Abbas**: DevOps engineer

- GitHub: [Sohail-DevOps](https://github.com/Sohail-DevOps)
- LinkedIn: (https://www.linkedin.com/in/sohailabbasdevops/)
