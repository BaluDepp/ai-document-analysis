# Putting StudyLens online (free)

The site runs as ONE web service: Django serves the API and the React website. A `Dockerfile` builds both.
You need three free accounts: GitHub (code), Neon (database), Render (hosting).

## 1. Upload the code to GitHub
1. Create an empty repository on github.com (name: studylens, Public or Private).
2. In the project folder (the one that contains `backend`, `frontend`, `Dockerfile`):
   ```
   git init
   git add .
   git status
   ```
   Check that `.env` and `db.sqlite3` are NOT in the list (the `.gitignore` already excludes them).
   ```
   git commit -m "StudyLens"
   git branch -M main
   git remote add origin https://github.com/YOUR_NAME/studylens.git
   git push -u origin main
   ```

## 2. Create the database (Neon)
1. Sign up at neon.tech and create a project.
2. Copy the **connection string** (starts with `postgresql://`). This is your `DATABASE_URL`.

Why not SQLite? Free hosts erase their disk on every restart, so a SQLite file (your accounts and documents) would be lost.

## 3. Create the website (Render)
1. Sign up at render.com with your GitHub account.
2. New > Web Service > choose your studylens repository.
3. Language: **Docker**. Instance type: **Free**.
4. Add these Environment Variables:

| Name | Value |
|---|---|
| DJANGO_DEBUG | False |
| DJANGO_SECRET_KEY | a long random text (make one: `python -c "import secrets;print(secrets.token_urlsafe(50))"`) |
| DATABASE_URL | the Neon connection string |
| AI_PROVIDER | gemini |
| AI_API_KEY | your NEW Gemini key |
| AI_MODEL | gemini-flash-lite-latest |
| AI_FALLBACK_MODEL | gemini-flash-latest |

5. Click Create Web Service. The first build takes several minutes.
6. Open the `https://....onrender.com` address Render shows you.

The app adds Render's address to its allowed hosts automatically. Using a custom domain? Also set
`DJANGO_ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS=https://yourdomain.com`.

## Good to know (free plan)
- The service sleeps after 15 minutes without visitors and takes about a minute to wake up. Open the link yourself before showing it to anyone.
- Uploaded files are deleted when the service restarts, but your documents' text, chunks and chat history live in the database, so the app keeps working.
- Everyone who uses your site shares your AI key's free quota.
- Never put your real key in GitHub, a README or a screenshot.

## Updating the live site
Change the code, then `git add .`, `git commit -m "message"`, `git push`. Render rebuilds automatically.
