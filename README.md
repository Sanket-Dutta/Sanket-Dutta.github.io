# Sanket Dutta’s Website

A small static portfolio and blog. Blog content is written in Markdown and built into `dist/` with Python.

## Add a section

Create a lowercase, hyphenated folder under `content/sections/`, then add a `section.md` file:

```text
Title: New section
Description: A short description shown on the site.
Order: 6
```

The `Order` field controls the section order on the home page.

## Add a post

Create a folder inside a section and add `post.md`:

```text
Title: A clear post title
Summary: A short description for post listings.
Date: 2026-12-19

Write the post in Markdown below the metadata.
```

The date uses `YYYY-MM-DD`. For a visible placeholder, use `Status: placeholder` and omit the date. When it is ready to publish, remove the placeholder status and add a date. To add a video, paste YouTube iframe HTML into the Markdown file. Keep images in the post folder and reference them with relative paths.

## Build and preview

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
.venv/bin/python -m http.server 8000 --directory dist
```

Open `http://localhost:8000` to preview. The generated `dist/` directory is ignored by Git.

## Publishing

The workflow in `.github/workflows/pages.yml` builds and deploys the site when changes are pushed to `main`. In the repository settings, choose **Settings → Pages → Build and deployment → GitHub Actions** as the publishing source. The workflow uses GitHub’s built-in deployment token and does not need a personal access token.
