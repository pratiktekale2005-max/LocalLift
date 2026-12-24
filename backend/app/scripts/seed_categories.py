"""Idempotent seed script for LocalLift multilingual business categories."""

from sqlalchemy import select

from app.core.database import get_engine
from app.models.business import BusinessCategory

DEFAULT_CATEGORIES: list[dict[str, object]] = [
    {
        "slug": "kirana-grocery",
        "name_en": "Kirana and Grocery",
        "name_mr": "किराणा आणि धान्य दुकान",
        "name_hi": "किराना और ग्रोसरी",
        "sort_order": 1,
    },
    {
        "slug": "clothing-fashion",
        "name_en": "Clothing and Fashion",
        "name_mr": "कपडे आणि फॅशन",
        "name_hi": "कपड़े और फैशन",
        "sort_order": 2,
    },
    {
        "slug": "food-spices",
        "name_en": "Food and Spices",
        "name_mr": "अन्नपदार्थ आणि मसाले",
        "name_hi": "खाद्य पदार्थ और मसाले",
        "sort_order": 3,
    },
    {
        "slug": "home-based-business",
        "name_en": "Home-Based Business",
        "name_mr": "घरगुती व्यवसाय",
        "name_hi": "घरेलू व्यवसाय",
        "sort_order": 4,
    },
    {
        "slug": "manufacturing",
        "name_en": "Manufacturing",
        "name_mr": "उत्पादन आणि उद्योग",
        "name_hi": "विनिर्माण (मैन्युफैक्चरिंग)",
        "sort_order": 5,
    },
    {
        "slug": "wholesale",
        "name_en": "Wholesale",
        "name_mr": "घाऊक व्यापार",
        "name_hi": "थोक व्यापार (होलसेल)",
        "sort_order": 6,
    },
    {
        "slug": "beauty-personal-care",
        "name_en": "Beauty and Personal Care",
        "name_mr": "सौंदर्य आणि वैयक्तिक निगा",
        "name_hi": "ब्यूटी और पर्सनल केयर",
        "sort_order": 7,
    },
    {
        "slug": "professional-services",
        "name_en": "Professional Services",
        "name_mr": "व्यावसायिक सेवा",
        "name_hi": "पेशेवर सेवाएं",
        "sort_order": 8,
    },
    {
        "slug": "other",
        "name_en": "Other",
        "name_mr": "इतर",
        "name_hi": "अन्य",
        "sort_order": 99,
    },
]


def seed_business_categories(db) -> int:
    """Insert or update the 9 standard business categories. Returns count added."""
    added = 0
    for item in DEFAULT_CATEGORIES:
        existing = db.scalars(
            select(BusinessCategory).where(BusinessCategory.slug == item["slug"])
        ).first()
        if existing is None:
            db.add(BusinessCategory(**item, is_active=True))
            added += 1
        else:
            existing.name_en = str(item["name_en"])
            existing.name_mr = str(item["name_mr"])
            existing.name_hi = str(item["name_hi"])
            existing.sort_order = int(item["sort_order"])
            existing.is_active = True
    db.commit()
    return added


def main() -> None:
    from sqlalchemy.orm import Session

    engine = get_engine()
    if engine is None:
        raise SystemExit("DATABASE_URL is not configured in backend/.env.")
    with Session(engine) as session:
        created = seed_business_categories(session)
        print(f"Seeded business categories successfully ({created} newly created).")


if __name__ == "__main__":
    main()
