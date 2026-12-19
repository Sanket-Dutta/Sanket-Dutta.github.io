# Sanket Dutta’s Website

A small static portfolio and blog. Blog content is written in Markdown and built into `dist/` with Python.

## Add a section

Create a lowercase, hyphenated folder under `content/sections/`, then add a `section.md` file:

```text
Title: New section
Order: 6
```

The `Order` field controls the section order in the topic directory. The site discovers section folders during every build. Their folder names become readable links in the desktop navigation and mobile menu, and their names also determine the section URLs. Rename a folder to update those links and URLs. The `Title` field controls the heading shown on the section page.

The first page is the About page, followed by a directory of topics. Each topic page is a blog-style archive with links to individual posts. All section links are generated from the folders, so a new section appears in the navigation after the next build. Contact details live on the separate Find Me page.

## Add a post

Create a folder inside a section and add `post.md`:

```text
Title: A clear post title

Write the post in Markdown below the metadata.
```

For a visible placeholder, use `Status: placeholder`. Placeholder posts appear in section archives and can be opened like regular posts. Posts are listed alphabetically by title. For YouTube videos, paste the embed iframe HTML into the Markdown file. Keep images in the post folder and reference them with relative paths.

The Music section contains two video posts. Musings can hold poems, short prose, and parodies. Add each piece in its own folder with a `post.md` file.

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
