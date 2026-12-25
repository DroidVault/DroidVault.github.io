# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Abhishek Sengar

import json

LICENSE_URL = "https://spdx.org/licenses/GPL-2.0-or-later.html"
SECTIONS = [("kpack", "/site/kpack/"), ("Tutorials", "/site/tutorials/")]
KPACK_PATH = "/site/kpack/"


def render_structured_data(page, site):
    if not page["indexed"]:
        return ""
    graph = [describe_page(page, site)]
    graph += [describe_website(site), describe_projects(site)] if page["path"] == "/" else [describe_breadcrumbs(page, site)]
    if page["path"] == KPACK_PATH:
        graph.append(describe_kpack(page, site))
    payload = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{payload}</script>'


def describe_author(site):
    return {
        "@type": "Person",
        "name": site["author"],
        "url": f"{site['origin']}/site/about/",
        "sameAs": site["author_profiles"],
    }


def describe_page(page, site):
    url = site["origin"] + page["path"]
    description = {
        "@type": page["kind"],
        "@id": f"{url}#page",
        "url": url,
        "name": page["title"],
        "description": page["description"],
        "inLanguage": "en",
        "isPartOf": {"@id": f"{site['origin']}/#website"},
    }
    if page["kind"] == "TechArticle":
        description |= {
            "headline": page["title"],
            "author": describe_author(site),
            "datePublished": page["published"],
            "image": site["origin"] + page["social_image"],
        }
    if page["kind"] == "ProfilePage":
        description["mainEntity"] = describe_author(site) | {"image": f"{site['origin']}/site/media/author.jpg"}
    if page["kind"] == "FAQPage":
        description["mainEntity"] = [
            {"@type": "Question", "name": entry["question"], "acceptedAnswer": {"@type": "Answer", "text": entry["answer"]}}
            for entry in site["faq"]
        ]
    return description


def describe_website(site):
    return {
        "@type": "WebSite",
        "@id": f"{site['origin']}/#website",
        "url": f"{site['origin']}/",
        "name": site["name"],
        "alternateName": "Droid Vault",
        "description": site["tagline"],
        "inLanguage": "en",
    }


def describe_projects(site):
    return {
        "@type": "ItemList",
        "name": f"{site['name']} projects",
        "itemListElement": [
            {"@type": "ListItem", "position": position, "name": project["name"], "url": site["origin"] + project["path"]}
            for position, project in enumerate(site["projects"], start=1)
        ],
    }


def describe_kpack(page, site):
    return {
        "@type": "SoftwareApplication",
        "name": "kpack",
        "description": page["description"],
        "applicationCategory": "DeveloperApplication",
        "operatingSystem": "macOS, Linux, Windows",
        "softwareVersion": site["version"],
        "downloadUrl": f"{site['origin']}/kpack.pyz",
        "codeRepository": site["repository"],
        "license": LICENSE_URL,
        "author": describe_author(site),
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }


def describe_breadcrumbs(page, site):
    trail = [(site["name"], "/")]
    trail += [(name, path) for name, path in SECTIONS if page["path"].startswith(path) and page["path"] != path]
    trail.append((page["short_title"], page["path"]))
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": position, "name": name, "item": site["origin"] + path}
            for position, (name, path) in enumerate(trail, start=1)
        ],
    }
