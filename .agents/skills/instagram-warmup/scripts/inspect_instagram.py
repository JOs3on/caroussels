"""Summarize one foreground Instagram screen from Android's UI hierarchy."""

import argparse
import json
import re
from collections import Counter
from xml.etree import ElementTree

import uiautomator2

PACKAGE = "com.instagram.android"
TABS = re.compile(r"^(home|search|explore|reels|profile|accueil|rechercher|explorer|profil)$", re.I)
REEL_CONTROL = re.compile(r"(like|comment|share|save|audio|reel|aimer|partager|enregistrer)", re.I)
CAPTION_IDS = re.compile(r"(caption|description)", re.I)
AUTHOR_IDS = re.compile(r"(author|username|user_name)", re.I)
REEL_COUNTS = {
    "like_count": "likes",
    "comment_count": "comments",
    "repost_count": "reposts",
    "ufi_text_component": "reshares",
    "save_count": "saves",
}


def summarize(xml, include_caption):
    nodes = [node for node in ElementTree.fromstring(xml).iter("node") if node.get("package") == PACKAGE]
    navigation = {}
    controls = set()
    captions = []
    authors = set()
    engagement = {}
    reel_author = next(
        (
            (node.get("text") or node.get("content-desc") or "").strip()
            for node in nodes
            if node.get("resource-id", "").endswith("/clips_author_username")
        ),
        "",
    )
    for node in nodes:
        resource = node.get("resource-id", "").split("/")[-1]
        text = (node.get("text") or "").strip()
        label = (node.get("content-desc") or "").strip()
        values = [value for value in (text, label) if value]
        for value in values:
            if TABS.fullmatch(value):
                navigation[value] = resource
        if resource and REEL_CONTROL.search(resource) and node.get("clickable") == "true":
            controls.add(resource)
        if resource == "clips_caption_component":
            for child in node.iter():
                caption = (child.get("text") or child.get("content-desc") or "").strip()
                if caption and caption.casefold() not in {"more", "see more", "voir plus"}:
                    captions.append(caption)
        elif CAPTION_IDS.search(resource) and values:
            captions.extend(values)
        if AUTHOR_IDS.search(resource) and values:
            authors.add(resource)
        if resource in REEL_COUNTS and values:
            engagement[REEL_COUNTS[resource]] = values[0]

    if reel_author:
        prefix = reel_author + " said "
        expanded = next(
            (
                value.removeprefix(prefix)
                for node in nodes
                for value in (node.get("text") or "", node.get("content-desc") or "")
                if value.startswith(prefix)
            ),
            "",
        )
        if expanded:
            captions = [expanded]

    result = {
        "instagram_elements": len(nodes),
        "elements_with_resource_ids": sum(bool(node.get("resource-id")) for node in nodes),
        "navigation": navigation,
        "reel_controls": sorted(controls),
        "caption_candidates": len(set(captions)),
        "author_element_ids": sorted(authors),
        "visible_engagement_counts": engagement,
        "element_types": dict(Counter(node.get("class", "").split(".")[-1] for node in nodes)),
    }
    if include_caption:
        result["caption_text"] = [caption[:280] for caption in dict.fromkeys(captions)][:3]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--caption", action="store_true", help="Include short caption candidates on a public Reel")
    args = parser.parse_args()
    device = uiautomator2.connect()
    activity = device.app_current()
    if activity.get("package") != PACKAGE:
        raise SystemExit("Bring Instagram to the foreground before running this check.")
    summary = summarize(device.dump_hierarchy(), args.caption)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
