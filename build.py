#!/usr/bin/env python3
"""Build the portfolio and folder-based blog into dist/."""

from __future__ import annotations

from datetime import date
from html import escape
from pathlib import Path
import re
import shutil
from string import Template
import sys

import markdown


ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content" / "sections"
TEMPLATES = ROOT / "templates"
OUTPUT = ROOT / "dist"
SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def read_markdown(path: Path) -> tuple[dict[str, str], str]:
    """Return Python-Markdown metadata and rendered body HTML."""
    parser = markdown.Markdown(
        extensions=["meta", "fenced_code", "tables", "sane_lists"]
    )
    body = parser.convert(path.read_text(encoding="utf-8"))
    metadata = {key: values[0].strip() for key, values in parser.Meta.items() if values}
    return metadata, body


def required(metadata: dict[str, str], key: str, path: Path) -> str:
    value = metadata.get(key, "").strip()
    if not value:
        raise ValueError(f"{path.relative_to(ROOT)} needs a {key.title()} field")
    return value


def template(name: str, **values: str) -> str:
    source = (TEMPLATES / name).read_text(encoding="utf-8")
    return Template(source).substitute(values)


def page(title: str, description: str, content: str) -> str:
    return template(
        "base.html",
        page_title=escape(title),
        description=escape(description, quote=True),
        content=content,
    )


def valid_slug(value: str, path: Path) -> str:
    if not SLUG_PATTERN.fullmatch(value):
        raise ValueError(f"Use a lowercase, hyphenated folder name at {path.relative_to(ROOT)}")
    return value


def section_data(section_dir: Path) -> dict[str, str | int | Path]:
    valid_slug(section_dir.name, section_dir)
    metadata, body = read_markdown(section_dir / "section.md")
    order_text = metadata.get("order", "999").strip()
    try:
        order = int(order_text)
    except ValueError as error:
        raise ValueError(f"Order must be a whole number in {section_dir / 'section.md'}") from error
    return {
        "slug": section_dir.name,
        "title": required(metadata, "title", section_dir / "section.md"),
        "description": metadata.get("description", "").strip(),
        "order": order,
        "body": body,
        "path": section_dir,
    }


def post_data(post_dir: Path, section: dict[str, str | int | Path]) -> dict[str, str | Path | date | bool]:
    valid_slug(post_dir.name, post_dir)
    source = post_dir / "post.md"
    metadata, body = read_markdown(source)
    status = metadata.get("status", "published").strip().lower()
    if status not in {"published", "placeholder"}:
        raise ValueError(f"Status must be published or placeholder in {source}")
    raw_date = metadata.get("date", "").strip()
    published_on = None
    if status == "published":
        if not raw_date:
            raise ValueError(f"Published posts need a Date field in {source}")
        try:
            published_on = date.fromisoformat(raw_date)
        except ValueError as error:
            raise ValueError(f"Use YYYY-MM-DD for Date in {source}") from error
    return {
        "slug": post_dir.name,
        "title": required(metadata, "title", source),
        "summary": metadata.get("summary", "").strip(),
        "status": status,
        "date": published_on,
        "body": body,
        "section_slug": str(section["slug"]),
        "section_title": str(section["title"]),
        "source_dir": post_dir,
        "url": f"/{section['slug']}/{post_dir.name}/",
    }


def post_label(post: dict[str, str | Path | date | bool]) -> str:
    published_on = post["date"]
    if isinstance(published_on, date):
        return published_on.strftime("%B %d, %Y").replace(" 0", " ")
    return "Placeholder"


def post_row(post: dict[str, str | Path | date | bool]) -> str:
    title = escape(str(post["title"]))
    summary = escape(str(post["summary"]))
    url = escape(str(post["url"]), quote=True)
    return template(
        "post-row.html",
        title=title,
        summary=f"<p>{summary}</p>" if summary else "",
        url=url,
        label=escape(post_label(post)),
    )


def write_page(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def copy_post_assets(post: dict[str, str | Path | date | bool], destination: Path) -> None:
    source_dir = Path(str(post["source_dir"]))
    for item in source_dir.iterdir():
        if item.name == "post.md" or item.name.startswith("."):
            continue
        target = destination / item.name
        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True)
        elif item.is_file():
            shutil.copy2(item, target)


def build() -> None:
    if not CONTENT.is_dir():
        raise ValueError(f"Missing content directory {CONTENT.relative_to(ROOT)}")

    shutil.rmtree(OUTPUT, ignore_errors=True)
    OUTPUT.mkdir(parents=True)
    shutil.copy2(ROOT / "site.css", OUTPUT / "site.css")

    sections: list[dict[str, str | int | Path | list]] = []
    posts: list[dict[str, str | Path | date | bool]] = []
    routes: set[str] = set()

    for section_dir in sorted(path for path in CONTENT.iterdir() if path.is_dir()):
        if not (section_dir / "section.md").is_file():
            raise ValueError(f"Add section.md to {section_dir.relative_to(ROOT)}")
        section = section_data(section_dir)
        section_posts = []
        for post_dir in sorted(path for path in section_dir.iterdir() if path.is_dir()):
            post_file = post_dir / "post.md"
            if not post_file.is_file():
                raise ValueError(f"Add post.md to {post_dir.relative_to(ROOT)}")
            post = post_data(post_dir, section)
            if post["url"] in routes:
                raise ValueError(f"Duplicate output URL {post['url']}")
            routes.add(str(post["url"]))
            section_posts.append(post)
            posts.append(post)
        section["posts"] = sorted(
            section_posts,
            key=lambda item: (item["date"] is None, item["date"] or date.min, str(item["title"]).lower()),
            reverse=True,
        )
        sections.append(section)

    sections.sort(key=lambda item: (int(item["order"]), str(item["title"]).casefold()))
    posts.sort(
        key=lambda item: (item["date"] is None, item["date"] or date.min, str(item["title"]).lower()),
        reverse=True,
    )

    section_cards = "\n".join(
        template(
            "section-card.html",
            title=escape(str(section["title"])),
            description=escape(str(section["description"])),
            url=f"/{section['slug']}/",
            count=str(len(section["posts"])),
            count_label="note" if len(section["posts"]) == 1 else "notes",
        )
        for section in sections
    )
    recent_posts = [post for post in posts if post["status"] == "published"][:6]
    recent_html = "\n".join(post_row(post) for post in recent_posts)
    home_content = template(
        "home.html",
        section_cards=section_cards,
        recent_posts=recent_html,
        recent_empty="<p class=\"archive-note\">Published writing will appear here.</p>" if not recent_posts else "",
    )
    write_page(OUTPUT / "index.html", page("Notes and Ideas", "Notes, projects, and ideas by Sanket Dutta.", home_content))

    for section in sections:
        slug = str(section["slug"])
        section_posts_html = "\n".join(
            template(
                "archive-post.html",
                title=escape(str(post["title"])),
                url=escape(str(post["url"]), quote=True),
                label=escape(post_label(post)),
                summary=f"<p>{escape(str(post['summary']))}</p>" if post["summary"] else "",
            )
            for post in section["posts"]
        )
        section_content = template(
            "section.html",
            title=escape(str(section["title"])),
            description=escape(str(section["description"])),
            posts=section_posts_html,
            empty="<p class=\"archive-note\">Posts in this section will appear here.</p>" if not section["posts"] else "",
        )
        write_page(
            OUTPUT / slug / "index.html",
            page(str(section["title"]), str(section["description"]), section_content),
        )

    for post in posts:
        title = escape(str(post["title"]))
        summary = escape(str(post["summary"]))
        post_content = template(
            "post.html",
            section_title=escape(str(post["section_title"])),
            section_url=f"/{post['section_slug']}/",
            title=title,
            summary=f"<p class=\"post-excerpt\">{summary}</p>" if summary else "",
            label=escape(post_label(post)),
            body=str(post["body"]),
        )
        output_dir = OUTPUT / str(post["section_slug"]) / str(post["slug"])
        write_page(output_dir / "index.html", page(str(post["title"]), str(post["summary"]), post_content))
        copy_post_assets(post, output_dir)

    about_content = (TEMPLATES / "about.html").read_text(encoding="utf-8")
    write_page(OUTPUT / "about.html", page("About Me", "About Sanket Dutta.", about_content))
    print(f"Built {len(posts)} posts across {len(sections)} sections in {OUTPUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    try:
        build()
    except (OSError, ValueError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        sys.exit(1)
