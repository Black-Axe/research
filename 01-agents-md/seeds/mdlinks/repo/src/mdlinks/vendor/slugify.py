# ghslug 0.3.0 - vendored copy. https://example.org/ghslug
# Copyright (c) 2022 ghslug contributors. MIT License.
"""GitHub-style heading slugs."""
import re


def slugify(heading):
    """'Hello, World!' -> 'hello-world'"""
    text = heading.strip().lower()
    text = re.sub(r"[^a-z0-9 _-]", "", text)
    return text.replace(" ", "-")
