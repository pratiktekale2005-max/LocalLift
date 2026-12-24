"""Idempotent seed script for configurable Indian Festival Marketing Calendar.

Lunar festival dates vary every year, so `configured_date` is intentionally left NULL
and `is_date_verified=False` until verified by an administrator. Fixed Gregorian dates
are marked accordingly.
"""

from sqlalchemy import select

from app.core.database import get_engine
from app.models.ai import FestivalCalendarEntry

DEFAULT_FESTIVALS: list[dict[str, object]] = [
    {
        "slug": "new-year",
        "name_en": "New Year",
        "name_mr": "नवीन वर्ष",
        "name_hi": "नया साल",
        "typical_month": 1,
        "is_lunar_calendar": False,
        "campaign_idea_en": "Thank returning customers and share your fresh New Year product catalogue.",
        "campaign_idea_mr": "जुन्या ग्राहकांचे आभार माना आणि नवीन वर्षाची प्रॉडक्ट लिस्ट शेअर करा.",
        "campaign_idea_hi": "ग्राहकों का धन्यवाद करें और नए साल का प्रोडक्ट कैटलॉग शेयर करें।",
    },
    {
        "slug": "makar-sankranti",
        "name_en": "Makar Sankranti",
        "name_mr": "मकर संक्रांत",
        "name_hi": "मकर संक्रांति",
        "typical_month": 1,
        "is_lunar_calendar": False,
        "campaign_idea_en": "Send warm Til-Gul greetings with a link to your featured seasonal items.",
        "campaign_idea_mr": "तिळगूळ शुभेच्छांसह तुमच्या खास प्रॉडक्ट्सची लिंक पाठवा.",
        "campaign_idea_hi": "मकर संक्रांति की शुभकामनाओं के साथ अपने खास प्रोडक्ट्स शेयर करें।",
    },
    {
        "slug": "republic-day",
        "name_en": "Republic Day",
        "name_mr": "प्रजासत्ताक दिन",
        "name_hi": "गणतंत्र दिवस",
        "typical_month": 1,
        "is_lunar_calendar": False,
        "campaign_idea_en": "Highlight local craftsmanship and India-made products from your business.",
        "campaign_idea_mr": "तुमच्या स्थानिक व स्वदेशी उत्पादनांची ओळख ग्राहकांना करून द्या.",
        "campaign_idea_hi": "अपने स्थानीय और स्वदेशी प्रोडक्ट्स की कहानी ग्राहकों के साथ साझा करें।",
    },
    {
        "slug": "maha-shivratri",
        "name_en": "Maha Shivratri",
        "name_mr": "महाशिवरात्री",
        "name_hi": "महाशिवरात्रि",
        "typical_month": 2,
        "is_lunar_calendar": True,
        "campaign_idea_en": "Share fasting/festival essentials or warm greeting messages for your community.",
        "campaign_idea_mr": "महाशिवरात्रीच्या शुभेच्छा व उपवासासाठी उपयुक्त उत्पादने शेअर करा.",
        "campaign_idea_hi": "महाशिवरात्रि की शुभकामनाएं और उपयोगी उत्पाद शेयर करें।",
    },
    {
        "slug": "holi",
        "name_en": "Holi",
        "name_mr": "होळी",
        "name_hi": "होली",
        "typical_month": 3,
        "is_lunar_calendar": True,
        "campaign_idea_en": "Promote festive packs, sweets, apparel, or seasonal greetings.",
        "campaign_idea_mr": "होळीच्या शुभेच्छा आणि सणासाठी खास वस्तूंची माहिती शेअर करा.",
        "campaign_idea_hi": "होली के शुभकामना संदेश और त्योहारी पैक शेयर करें।",
    },
    {
        "slug": "gudi-padwa",
        "name_en": "Gudi Padwa",
        "name_mr": "गुढीपाडवा",
        "name_hi": "गुड़ी पड़वा",
        "typical_month": 4,
        "is_lunar_calendar": True,
        "campaign_idea_en": "Invite Maharashtra families to explore your festive/new-year arrivals.",
        "campaign_idea_mr": "गुढीपाडव्याच्या मुहूर्तावर नवीन प्रॉडक्ट्स व भेटवस्तूंची माहिती द्या.",
        "campaign_idea_hi": "गुड़ी पड़वा के अवसर पर नए उत्पादों और शुभकामनाओं के साथ संपर्क करें।",
    },
    {
        "slug": "ramzan-eid",
        "name_en": "Ramzan & Eid",
        "name_mr": "रमजान आणि ईद",
        "name_hi": "रमज़ान और ईद",
        "typical_month": 4,
        "is_lunar_calendar": True,
        "campaign_idea_en": "Share Eid greetings and curated gift/food/clothing collections.",
        "campaign_idea_mr": "ईदच्या शुभेच्छांसह खास खाद्यपदार्थ, कपडे व भेटवस्तू शेअर करा.",
        "campaign_idea_hi": "ईद की शुभकामनाओं के साथ अपने खास प्रोडक्ट्स और गिफ्ट पैक शेयर करें।",
    },
    {
        "slug": "independence-day",
        "name_en": "Independence Day",
        "name_mr": "स्वातंत्र्य दिन",
        "name_hi": "स्वतंत्रता दिवस",
        "typical_month": 8,
        "is_lunar_calendar": False,
        "campaign_idea_en": "Share an Independence Day message celebrating local entrepreneurs.",
        "campaign_idea_mr": "स्थानिक उद्योजकतेचा गौरव करणारा स्वातंत्र्य दिनाचा संदेश शेअर करा.",
        "campaign_idea_hi": "स्थानीय उद्यमियों का सम्मान करते हुए स्वतंत्रता दिवस संदेश साझा करें।",
    },
    {
        "slug": "ganesh-chaturthi",
        "name_en": "Ganesh Chaturthi",
        "name_mr": "गणेश चतुर्थी",
        "name_hi": "गणेश चतुर्थी",
        "typical_month": 9,
        "is_lunar_calendar": True,
        "campaign_idea_en": "Share Bappa welcome greetings and festival-ready products early.",
        "campaign_idea_mr": "गणेशोत्सवासाठी सजावट, मिठाई व भेटवस्तूंची आगाऊ माहिती द्या.",
        "campaign_idea_hi": "गणेश उत्सव की शुभकामनाओं और त्योहारी प्रोडक्ट्स की सूची साझा करें।",
    },
    {
        "slug": "navratri",
        "name_en": "Navratri",
        "name_mr": "नवरात्री",
        "name_hi": "नवरात्रि",
        "typical_month": 10,
        "is_lunar_calendar": True,
        "campaign_idea_en": "Plan 9-day highlight posts featuring one product per day.",
        "campaign_idea_mr": "नवरात्रीचे ९ दिवस रोज एका खास उत्पादनाची पोस्ट शेअर करा.",
        "campaign_idea_hi": "नवरात्रि के 9 दिनों में हर दिन एक खास प्रोडक्ट हाइलाइट करें।",
    },
    {
        "slug": "dussehra",
        "name_en": "Dussehra",
        "name_mr": "दसरा",
        "name_hi": "दशहरा",
        "typical_month": 10,
        "is_lunar_calendar": True,
        "campaign_idea_en": "Send auspicious Dussehra greetings highlighting your flagship offerings.",
        "campaign_idea_mr": "दसऱ्याच्या शुभ मुहूर्तावर तुमच्या मुख्य प्रॉडक्ट्सची माहिती द्या.",
        "campaign_idea_hi": "दशहरा शुभकामनाओं के साथ अपने प्रमुख उत्पाद साझा करें।",
    },
    {
        "slug": "diwali",
        "name_en": "Diwali",
        "name_mr": "दिवाळी",
        "name_hi": "दिवाली",
        "typical_month": 11,
        "is_lunar_calendar": True,
        "campaign_idea_en": "Launch Diwali gift hampers, pre-order notices, and festive catalogue links.",
        "campaign_idea_mr": "दिवाळी गिफ्ट पॅक, फराळ किंवा सणासाठी प्री-ऑर्डर संदेश पाठवा.",
        "campaign_idea_hi": "दिवाली गिफ्ट पैक और प्री-ऑर्डर की जानकारी पहले से साझा करें।",
    },
    {
        "slug": "christmas",
        "name_en": "Christmas",
        "name_mr": "ख्रिसमस",
        "name_hi": "क्रिसमस",
        "typical_month": 12,
        "is_lunar_calendar": False,
        "campaign_idea_en": "Share warm holiday greetings and year-end product bundles.",
        "campaign_idea_mr": "ख्रिसमस व वर्षाअखेरच्या शुभेच्छा आणि खास कॉम्बो शेअर करा.",
        "campaign_idea_hi": "क्रिसमस की शुभकामनाएं और साल के अंत के खास पैक शेयर करें।",
    },
]


def seed_festivals(db) -> int:
    added = 0
    for item in DEFAULT_FESTIVALS:
        existing = db.scalars(
            select(FestivalCalendarEntry).where(FestivalCalendarEntry.slug == item["slug"])
        ).first()
        if existing is None:
            db.add(FestivalCalendarEntry(**item))
            added += 1
    db.commit()
    return added


def main() -> None:
    from sqlalchemy.orm import Session

    engine = get_engine()
    if engine is None:
        raise SystemExit("DATABASE_URL is not configured in backend/.env.")
    with Session(engine) as session:
        created = seed_festivals(session)
        print(f"Seeded festival calendar entries ({created} newly created).")


if __name__ == "__main__":
    main()
