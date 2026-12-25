#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import hashlib
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from build_single_file import SINGLE_FILE, build_single_file
from code_samples import render_sample
from kpack import __version__
from kpack.catalog import load_catalog, versioned_coordinate
from kpack.starter import STARTER_SOURCE
from markdown import render_code, render_markdown
from structured_data import render_structured_data

SITE_SOURCE = REPO_ROOT / "site-src"
PAGES_SOURCE = SITE_SOURCE / "pages"
STATIC_SOURCE = SITE_SOURCE / "static"
OUTPUT_DIRECTORY = REPO_ROOT / "site"
SOCIAL_IMAGE_PATH = "/site/media/social-card.jpg"
KPACK_SOCIAL_IMAGE_PATH = "/site/media/kpack-social-card.jpg"
KPACK_PATH = "/site/kpack/"
KPACK_TAGLINE = "Android apps from just your Kotlin code"

LONGEST_TITLE = 65
SHORTEST_DESCRIPTION = 70
LONGEST_DESCRIPTION = 165
FINGERPRINT_LENGTH = 8
BYTES_PER_KILOBYTE = 1024

TOKEN_PATTERN = re.compile(r"\{\{([\w-]+)((?: [\w./-]+)*)\}\}")
REFERENCE_PATTERN = re.compile(r'(?:href|src)="(/(?!/)[^"#?]*)?(?:\?[^"#]*)?(?:#([\w-]+))?"')
ID_PATTERN = re.compile(r'\bid="([^"]+)"')
IMAGE_PATTERN = re.compile(r"<img\b[^>]*>")
SECTION_HEADING_PATTERN = re.compile(r'<h2 id="([^"]+)">(.*?)</h2>')
MAIN_HEADING_PATTERN = re.compile(r"<h1\b")


def build_site():
    build_single_file()
    site = load_site()
    refuse_incomplete_dates(site["pages"])
    reset_output()
    rendered_pages = [write_page(page, site) for page in site["pages"]]
    refuse_poor_search_metadata(site["pages"])
    refuse_malformed_pages(rendered_pages)
    refuse_broken_links(rendered_pages)
    write_sitemap(site)
    write_robots(site)
    print(f"built {len(rendered_pages)} pages")


def load_site():
    settings = read_json(SITE_SOURCE / "site.json")
    pages = [with_defaults(page, settings) for page in read_json(SITE_SOURCE / "pages.json")]
    return {
        **settings,
        "pages": pages,
        "layout": (SITE_SOURCE / "layout.html").read_text(),
        "resources": read_json(SITE_SOURCE / "resources.json"),
        "faq": read_json(SITE_SOURCE / "faq.json"),
        "catalog": load_catalog(),
        "projects": read_json(SITE_SOURCE / "projects.json"),
        "version": __version__,
    }


def with_defaults(page, settings):
    is_about_kpack = page["path"].startswith(KPACK_PATH)
    defaults = {
        "indexed": True,
        "kind": "WebPage",
        "template": "plain",
        "social_image": KPACK_SOCIAL_IMAGE_PATH if is_about_kpack else SOCIAL_IMAGE_PATH,
        "social_text": f"kpack: {KPACK_TAGLINE}" if is_about_kpack else settings["social_text"],
    }
    return defaults | page


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def reset_output():
    if OUTPUT_DIRECTORY.exists():
        shutil.rmtree(OUTPUT_DIRECTORY)
    shutil.copytree(STATIC_SOURCE, OUTPUT_DIRECTORY, ignore=shutil.ignore_patterns(".*"))
    (REPO_ROOT / ".nojekyll").write_text("")


def write_page(page, site):
    values = {
        "title": html.escape(page["title"]),
        "description": html.escape(page["description"]),
        "canonical": site["origin"] + page["path"],
        "robots": "index, follow, max-image-preview:large" if page["indexed"] else "noindex",
        "social-type": "article" if page["kind"] == "TechArticle" else "website",
        "social-image": site["origin"] + page["social_image"],
        "social-text": html.escape(page["social_text"]),
        "body-class": f"page-{page['template']}",
        "structured-data": render_structured_data(page, site),
        "styles": fingerprinted("styles.css"),
        "script": fingerprinted("site.js"),
        "repository": site["repository"],
        "content": render_content(page, site),
    }
    markup = mark_current_link(TOKEN_PATTERN.sub(lambda match: values[match.group(1)], site["layout"]), page["path"])
    target = output_path_for(page["path"])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(markup, encoding="utf-8")
    return {"path": page["path"], "html": markup}


def render_content(page, site):
    source = PAGES_SOURCE / page["source"]
    text = source.read_text(encoding="utf-8")
    if source.suffix != ".md":
        return fill_tokens(text, site)
    body = fill_tokens(render_markdown(fill_tokens(text, site, only_values=True)), site)
    if page["template"] not in ("docs", "tutorial"):
        return f'<article class="prose narrow">{body}</article>'
    extras = render_official_links(site, page) + render_neighbors(site, page)
    return (
        f'<div class="reading">{render_sidebar(site, page)}'
        f'<article class="prose">{body}{extras}</article>{render_page_contents(body)}</div>'
    )


def fill_tokens(markup, site, only_values=False):
    single_file_url = f"{site['origin']}/{SINGLE_FILE.name}"
    toolchain = site["catalog"].toolchain
    values = {
        "origin": site["origin"],
        "repository": site["repository"],
        "download": single_file_url,
        "version": site["version"],
        "file-size": f"{SINGLE_FILE.stat().st_size // BYTES_PER_KILOBYTE} KB",
        "checksum": hashlib.sha256(SINGLE_FILE.read_bytes()).hexdigest(),
        "package-count": str(len(site["catalog"].packages)),
        "kotlin-version": toolchain.kotlin,
        "plugin-version": toolchain.android_gradle_plugin,
    }
    renderers = {
        "code": lambda path, *names: render_sample(REPO_ROOT, site["repository"], path, names),
        "package-reference": lambda: render_package_reference(site["catalog"]),
        "package-cloud": lambda: render_package_cloud(site["catalog"]),
        "resource-groups": lambda: render_resource_groups(site),
        "resource-topics": lambda: render_resource_topics(site["resources"]),
        "tutorial-cards": lambda: render_tutorial_cards(site),
        "starter-code": lambda: render_code(STARTER_SOURCE.strip(), "kotlin", "counter/src/App.kt"),
        "projects": lambda kind: render_projects(site["projects"], kind),
        "faq": lambda: render_faq(site["faq"]),
        "faq-highlights": lambda: render_faq([entry for entry in site["faq"] if entry.get("highlight")]),
    }

    def render(match):
        name, arguments = match.group(1), match.group(2).split()
        if name in values:
            return values[name]
        if name not in renderers:
            raise SystemExit(f"unknown token {match.group(0)}")
        return match.group(0) if only_values else renderers[name](*arguments)

    return TOKEN_PATTERN.sub(render, markup)


def render_sidebar(site, page):
    entries = [entry for entry in site["pages"] if entry["template"] == page["template"]]
    links = "".join(f'<li><a data-nav href="{entry["path"]}">{html.escape(entry["short_title"])}</a></li>' for entry in entries)
    heading = "Tutorials" if page["template"] == "tutorial" else "kpack docs"
    return f'<nav class="sidebar" aria-label="{heading}"><details open><summary>{heading}</summary><ul>{links}</ul></details></nav>'


def render_page_contents(body):
    headings = SECTION_HEADING_PATTERN.findall(body)
    links = "".join(f'<li><a href="#{identifier}">{label}</a></li>' for identifier, label in headings)
    return f'<nav class="contents" aria-label="On this page"><h2>On this page</h2><ul>{links}</ul></nav>' if links else "<span></span>"


def render_official_links(site, page):
    slug = page["path"].rstrip("/").split("/")[-1]
    links = [link for group in site["resources"] for link in group["links"] if slug in link.get("pages", [])]
    if not links:
        return ""
    return f'<section class="official"><h2 id="official-documentation">Official documentation</h2>{render_links(links)}</section>'


def render_links(links):
    items = "".join(
        f'<li><a href="{html.escape(link["url"])}">{html.escape(link["title"])}</a> <span>{html.escape(link["about"])}</span></li>'
        for link in links
    )
    return f'<ul class="link-list">{items}</ul>'


def render_neighbors(site, page):
    siblings = [entry for entry in site["pages"] if entry["template"] == page["template"]]
    index = siblings.index(page)
    previous_page = siblings[index - 1] if index > 0 else None
    next_page = siblings[index + 1] if index + 1 < len(siblings) else None
    links = [
        f'<a class="{direction}" href="{neighbor["path"]}"><span>{label}</span>{html.escape(neighbor["short_title"])}</a>'
        for direction, label, neighbor in (("previous", "Previous", previous_page), ("next", "Next", next_page))
        if neighbor
    ]
    return f'<nav class="neighbors" aria-label="More pages">{"".join(links)}</nav>'


def render_package_reference(catalog):
    return "".join(render_package(catalog, package) for package in catalog.packages.values())


def render_package(catalog, package):
    libraries = "".join(
        f"<li><code>{html.escape(versioned_coordinate(item, package.version))}</code></li>"
        for item in (*package.implementation, *package.ksp)
    )
    facts = [
        ("Also adds", ", ".join(f'<a href="#{name}">{name}</a>' for name in package.requires)),
        ("Permissions", ", ".join(f"<code>{name.upper()}</code>" for name in package.permissions)),
        ("Gradle plugins", ", ".join(f"<code>{catalog.plugins[name].id}</code>" for name in package.plugins)),
    ]
    fact_rows = "".join(f"<dt>{label}</dt><dd>{value}</dd>" for label, value in facts if value)
    return (
        f'<section class="package"><h3 id="{package.name}">{package.name} <small>{package.version}</small></h3>'
        f'<p>{html.escape(package.description)}. <a href="{html.escape(package.docs)}">Official docs</a></p>'
        f'<ul class="libraries">{libraries}</ul>{f"<dl>{fact_rows}</dl>" if fact_rows else ""}</section>'
    )


def render_package_cloud(catalog):
    links = "".join(f'<li><a href="/site/kpack/docs/packages/#{name}">{name}</a></li>' for name in catalog.packages)
    return f'<ul class="package-cloud">{links}</ul>'


def render_resource_topics(groups):
    links = "".join(f'<li><a href="#{anchor_for(group["title"])}">{html.escape(group["title"])}</a></li>' for group in groups)
    return f'<nav aria-label="Topics"><ul class="topic-jumps">{links}</ul></nav>'


def render_resource_groups(site):
    return "".join(render_resource_group(site, group) for group in site["resources"])


def render_resource_group(site, group):
    return (
        f'<section class="topic"><div class="topic-panel topic-{group["tint"]}">'
        f'<img src="/site/media/topics/{group["art"]}.svg" alt="" width="280" height="150">'
        f'<h2 id="{anchor_for(group["title"])}">{html.escape(group["title"])}</h2><p>{html.escape(group["summary"])}</p>'
        f'{render_related_tutorials(site, group)}</div>{render_links(group["links"])}</section>'
    )


def render_related_tutorials(site, group):
    paths = {f"/site/tutorials/{slug}/" for link in group["links"] for slug in link.get("pages", [])}
    links = "".join(
        f'<li><a href="{page["path"]}">{html.escape(page["short_title"])}</a></li>' for page in site["pages"] if page["path"] in paths
    )
    return f'<h3>Our tutorials</h3><ul>{links}</ul>'


def anchor_for(title):
    return re.sub("[^a-z]+", "-", title.lower())


def render_tutorial_cards(site):
    tutorials = [page for page in site["pages"] if page["template"] == "tutorial"]
    cards = "".join(
        f'<li><a class="card" href="{page["path"]}"><span class="label label-{anchor_for(page["topic"])}">{html.escape(page["topic"])}</span>'
        f'<h3>{html.escape(page["short_title"])}</h3><p>{html.escape(page["description"])}</p></a></li>'
        for page in tutorials
    )
    return f'<ul class="cards">{cards}</ul>'


def render_projects(projects, kind):
    cards = "".join(render_project(project) for project in projects if project["kind"] == kind)
    return f'<ul class="projects">{cards}</ul>'


def render_project(project):
    return (
        f'<li><a class="project-card" href="{project["path"]}">'
        f'<img src="{project["image"]}" alt="{html.escape(project["image_text"])}" width="2400" height="1080" loading="lazy">'
        f'<h3>{html.escape(project["name"])}</h3><p>{html.escape(project["summary"])}</p></a></li>'
    )


def render_faq(entries):
    return '<div class="faq-list">' + "".join(
        f'<details><summary>{html.escape(entry["question"])}</summary><p>{html.escape(entry["answer"])}</p></details>'
        for entry in entries
    ) + "</div>"


def output_path_for(url_path):
    relative_path = url_path.lstrip("/")
    return REPO_ROOT / (relative_path + "index.html" if not relative_path or url_path.endswith("/") else relative_path)


def fingerprinted(static_name):
    content = (STATIC_SOURCE / static_name).read_bytes()
    return f"/site/{static_name}?v={hashlib.sha256(content).hexdigest()[:FINGERPRINT_LENGTH]}"


def mark_current_link(markup, url_path):
    return markup.replace(f'<a data-nav href="{url_path}"', f'<a data-nav aria-current="page" href="{url_path}"')


def refuse_incomplete_dates(pages):
    stop_on("dates must be written as YYYY-MM-DD", [
        f"{page['path']} {field} is {page[field]}"
        for page in pages
        for field in ("published", "updated")
        if field in page and not is_complete_date(page[field])
    ])


def is_complete_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def refuse_poor_search_metadata(pages):
    problems = []
    indexed_pages = [page for page in pages if page["indexed"]]
    for page in indexed_pages:
        if len(page["title"]) > LONGEST_TITLE:
            problems.append(f"{page['path']} title has {len(page['title'])} characters, the limit is {LONGEST_TITLE}")
        if not SHORTEST_DESCRIPTION <= len(page["description"]) <= LONGEST_DESCRIPTION:
            problems.append(f"{page['path']} description has {len(page['description'])} characters")
    for field in ("title", "description"):
        if len({page[field] for page in indexed_pages}) < len(indexed_pages):
            problems.append(f"two pages share a {field}")
    stop_on("poor search metadata", problems)


def refuse_malformed_pages(rendered_pages):
    problems = []
    for page in rendered_pages:
        ids = ID_PATTERN.findall(page["html"])
        repeated_ids = sorted({name for name in ids if ids.count(name) > 1})
        if repeated_ids:
            problems.append(f"{page['path']} repeats ids: {', '.join(repeated_ids)}")
        if len(MAIN_HEADING_PATTERN.findall(page["html"])) != 1:
            problems.append(f"{page['path']} must have exactly one h1")
        if any("alt=" not in image for image in IMAGE_PATTERN.findall(page["html"])):
            problems.append(f"{page['path']} has an image without alt text")
    stop_on("malformed pages", problems)


def refuse_broken_links(rendered_pages):
    ids_by_path = {page["path"]: set(ID_PATTERN.findall(page["html"])) for page in rendered_pages}
    problems = []
    for page in rendered_pages:
        for path, fragment in REFERENCE_PATTERN.findall(page["html"]):
            target = path or page["path"]
            if target != "/sitemap.xml" and not output_path_for(target).is_file():
                problems.append(f"{page['path']} -> {target}")
            elif fragment and target in ids_by_path and fragment not in ids_by_path[target]:
                problems.append(f"{page['path']} -> {target}#{fragment}")
    for image_path in (SOCIAL_IMAGE_PATH, KPACK_SOCIAL_IMAGE_PATH):
        if not output_path_for(image_path).is_file():
            problems.append(f"missing {image_path}, run scripts/render_media.py")
    stop_on("broken links", problems)


def stop_on(heading, problems):
    if problems:
        raise SystemExit(f"{heading}:\n  " + "\n  ".join(problems))


def write_sitemap(site):
    entries = "".join(
        f"  <url><loc>{site['origin']}{page['path']}</loc><lastmod>{page['updated']}</lastmod></url>\n"
        for page in site["pages"]
        if page["indexed"]
    )
    (REPO_ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}</urlset>\n'
    )


def write_robots(site):
    (REPO_ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {site['origin']}/sitemap.xml\n")


if __name__ == "__main__":
    build_site()
