import re

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def slugify(value: str, fallback: str = "business") -> str:
    """Convert arbitrary business names into safe lowercase kebab-case slugs."""
    slug = _NON_ALNUM.sub("-", value.strip().lower()).strip("-")
    slug = slug[:90].strip("-")
    return slug or fallback
