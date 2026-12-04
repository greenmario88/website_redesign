"""Constants for the static site build: business facts, pages, images, budget."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIR = ROOT / "content"
SITE_DIR = ROOT / "site"
BASE_URL = "https://candidpixelsbooth.com"

BUSINESS = {
    "name": "Candid Pixels LLC",
    "tagline": "A Photobooth Company",
    "phone_display": "(469) 212-9004",
    "phone_href": "tel:+14692129004",
    "phone_e164": "+1-469-212-9004",
    "email": "info@candidpixelsbooth.com",
    "instagram": "https://www.instagram.com/candidpixelsbooth",
    "facebook": "https://www.facebook.com/candidpixelsbooth",
    "area": "Dallas–Fort Worth (DFW) & North Texas",
    "since": "2022",
}
# Pricing-page widget; used ONLY as the #book fallback link.
HONEYBOOK_URL = ("https://www.honeybook.com/widget/candid_pixels_llc_212954/"
                 "cf_id/627fcec37f43ed002a98cdb7")
# HoneyBook website placement embedded on the contact page (#book). Same form as the live site.
HONEYBOOK_PLACEMENT_ID = "6211352c97353f0008c2f009"
# Label shown on the highlighted (Gold) pricing card. Empty string hides the
# ribbon and the highlight.
FEATURED_LABEL = "Recommended"
IMAGE_BUDGET_BYTES = 5 * 1024 * 1024
MAX_IMAGE_FILE_BYTES = 400 * 1024


@dataclass(frozen=True)
class Page:
    slug: str
    path: str
    out: str
    title: str
    description: str
    nav_key: str | None
    in_sitemap: bool
    jsonld: bool
    preload: str | None


PAGES: list[Page] = [
    Page("index", "/", "index.html", "Photo Booth | Candid Pixels LLC | Texas",
         "Candid Pixels, LLC is a photo booth rental company serving the DFW area. "
         "We promise to bring excitement and fun to your next event.",
         None, True, True, "home-hero"),
    Page("pricing", "/pricing/", "pricing/index.html", "Pricing | Candid Pixels LLC | Texas",
         "Photo booth rental packages in DFW: Bronze $400, Silver $600, Gold $800 and "
         "Platinum $1000 for 4 hours, plus 2-hour Instant Book booths from $150.",
         "pricing", True, False, None),
    Page("services", "/services/", "services/index.html", "Services | Candid Pixels LLC | Texas",
         "Candid Pixels, LLC provides a fun experience with our photo booth through photos, GIFs, "
         "Boomerangs, videos and more for amazing memories that last forever! "
         "Packages are personalized to your event.",
         "services", True, False, None),
    Page("about-us", "/about-us/", "about-us/index.html", "About Us | Candid Pixels LLC | Texas",
         "We are a veteran owned, husband and wife duo who loves capturing memories through photo "
         "booths. Let us help you capture your pixel perfect memories!",
         "about", True, False, None),
    Page("get-in-touch", "/get-in-touch/", "get-in-touch/index.html",
         "Contact Us | Candid Pixels LLC | Texas",
         "Contact Candid Pixels LLC for a free consultation. Call (469) 212-9004 or email "
         "info@candidpixelsbooth.com. Serving DFW and North Texas.",
         "contact", True, False, None),
    Page("404", "/404.html", "404.html", "Page Not Found | Candid Pixels LLC",
         "The page you were looking for could not be found.", None, False, False, None),
]


@dataclass(frozen=True)
class ImageSource:
    file: str
    widths: tuple[int, ...]
    formats: tuple[str, ...]
    crop: tuple[int, int, int, int] | None = None


_P = "8c00e8_"
IMAGES: dict[str, ImageSource] = {
    "hero-rooftop": ImageSource(_P + "e088d64dfdcd419aab92a8b69aaccacd_mv2.jpg", (480, 960, 1600), ("jpg", "webp")),
    "corporate-conference": ImageSource(_P + "d3309b825e2d4806bc6afbe1b3cf040ef000.jpg", (480, 960), ("jpg", "webp")),
    "holiday-party": ImageSource(_P + "954c4f44bbe04c3d9a1c6883ea3b9d26_mv2.jpg", (480, 960), ("jpg", "webp")),
    "event-corporate": ImageSource(_P + "88b29467f99245f0a351886a532581f4_mv2.jpg", (480, 960), ("jpg", "webp")),
    "event-wedding": ImageSource(_P + "543a812c7c754e5cb32103d4bd89a9d1_mv2.jpg", (480, 960), ("jpg", "webp")),
    "event-school": ImageSource(_P + "976ce48d017f46a1b1741c6cb05a48ec_mv2.jpg", (480, 960), ("jpg", "webp")),
    "event-private": ImageSource(_P + "3870604d8eed4297a7546b37a8716a55_mv2.jpg", (480, 960), ("jpg", "webp")),
    "event-fitness": ImageSource(_P + "b0613e108d5e49f8a7a0134daf28fa43_mv2.jpg", (480, 960), ("jpg", "webp")),
    "event-nonprofit": ImageSource(_P + "8d9efe2cec0a481b93929e25e086c633_mv2.jpg", (480, 960), ("jpg", "webp")),
    "owners": ImageSource(_P + "4d7841d830f0481ba55c8d76da03ff2d_mv2.jpg", (288,), ("jpg", "webp")),
    "logo-wordmark": ImageSource(_P + "5d2888b91a4145e5af3d5aa6ac0d0a46_mv2.png", (250, 500), ("png", "webp"),
                                 crop=(0, 204, 500, 341)),
    "logo-badge": ImageSource(_P + "95ef3faecc214d5897f7eadbe1a3913a_mv2.png", (96, 192), ("png", "webp")),
    "tier-bronze": ImageSource(_P + "d7430f463d8d4bb69d4814f8b970ddb2_mv2.png", (96, 192), ("png", "webp")),
    "tier-silver": ImageSource(_P + "6588327405924b8b95025eab5ff545d2_mv2.png", (96, 192), ("png", "webp")),
    "tier-gold": ImageSource(_P + "3a341d4024614694beb5b45bf1f82717_mv2.png", (96, 192), ("png", "webp")),
    "tier-platinum": ImageSource(_P + "2f8ae5b9dd564098a396dabfde49a6f4_mv2.png", (96, 192), ("png", "webp")),
}


@dataclass(frozen=True)
class PictureUse:
    image: str
    alt: str
    sizes: str
    cls: str = ""
    eager: bool = False
    priority: bool = True  # fetchpriority="high" when eager


_EVENT_SIZES = "(min-width: 900px) 45vw, 100vw"
_CARD_SIZES = "(min-width: 1200px) 380px, (min-width: 640px) 50vw, 100vw"
_CORP_SIZES = "(min-width: 900px) 30vw, 100vw"
_OWNERS_ALT = "The husband-and-wife owners of Candid Pixels"
EVENT_ALTS = {
    "corporate": "Employees posing with props at an office photo booth",
    "wedding": "Bride and groom posing at the photo booth in front of a gold sequin backdrop",
    "school": "Two friends posing in front of a pink banana-leaf backdrop",
    "private": "Guest posing in front of a floral backdrop at a private celebration",
    "fitness": "Fitness studio members posing in front of a green screen",
    "nonprofit": "Guests posing at a floral arch backdrop at an evening event",
}

PICTURES: dict[str, PictureUse] = {
    "home-hero": PictureUse(
        "hero-rooftop",
        "Friends laughing with props in front of the Candid Pixels photo booth at a rooftop party at sunset",
        "100vw", "hero__img", True),
    "home-corporate-1": PictureUse(
        "corporate-conference", "Conference attendee posing at the photo booth during a corporate event",
        _CORP_SIZES),
    "home-corporate-2": PictureUse(
        "holiday-party", "Coworkers posing together at the photo booth during a corporate holiday party",
        _CORP_SIZES),
    "home-owners": PictureUse("owners", _OWNERS_ALT, "288px"),
    "about-owners": PictureUse("owners", _OWNERS_ALT, "288px"),
    "logo-header": PictureUse("logo-wordmark", "Candid Pixels – A Photobooth Company home",
                              "175px", "site-logo__img", True, False),
    "logo-footer": PictureUse("logo-badge", "Candid Pixels logo", "96px"),
}
for _k, _alt in EVENT_ALTS.items():
    PICTURES[f"event-{_k}"] = PictureUse(f"event-{_k}", _alt, _EVENT_SIZES)
    PICTURES[f"card-event-{_k}"] = PictureUse(f"event-{_k}", _alt, _CARD_SIZES)
for _t in ("bronze", "silver", "gold", "platinum"):
    PICTURES[f"tier-{_t}"] = PictureUse(f"tier-{_t}", "", "96px", "tier-badge")

OG_IMAGE = "hero-rooftop-1600.jpg"
