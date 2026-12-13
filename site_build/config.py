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
IMAGE_BUDGET_BYTES = 16 * 1024 * 1024
BACKDROP_IMAGE_BUDGET_BYTES = 12 * 1024 * 1024  # all assets/img/backdrop-* files together
BACKDROP_THUMB_MAX_BYTES = 40 * 1024  # each backdrop-*-160.* and backdrop-*-320.* file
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
         "Build and price your photo booth rental in DFW: Bronze $400, Silver $600, Gold $800 and "
         "Platinum $1000 for 4 hours, 2-hour Instant Book booths from $150, or build your own "
         "à la carte.",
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
    dir: str = "media"  # subfolder of content/ holding the source file ("vendor" for third-party images)
    # (x0, y0, x1, y1) in % of the full image: when set, each width is the whole image resized to that width and
    # then cropped to this box (a "banner" layer that matches the full-size derivative pixel for pixel).
    box: tuple[float, float, float, float] | None = None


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
    # Third-party product image (content/vendor/salsa-2). The original is 882x882 with the carry case on
    # the left; the owner approved a booth-only rectangular crop (R6 exception). Columns 478-483 are fully
    # transparent, so x=484..600 is the booth and stand only. Crop and resize only; no pixel edits.
    "salsa-2": ImageSource("salsa-2/Salsa_2_Booth_A_1.png", (240, 480), ("png", "webp"),
                           crop=(484, 295, 600, 871), dir="vendor"),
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
    # Eager: the stage image is part of the first-paint builder.
    "builder-stage": PictureUse("salsa-2", "Salsa 2 photo booth", "(min-width: 900px) 58px, 39px",
                                "stage__booth", eager=True, priority=False),
}
for _k, _alt in EVENT_ALTS.items():
    PICTURES[f"event-{_k}"] = PictureUse(f"event-{_k}", _alt, _EVENT_SIZES)
    PICTURES[f"card-event-{_k}"] = PictureUse(f"event-{_k}", _alt, _CARD_SIZES)
for _t in ("bronze", "silver", "gold", "platinum"):
    PICTURES[f"tier-{_t}"] = PictureUse(f"tier-{_t}", "", "96px", "tier-badge")

# Backdrop photos (owner-provided, used whole, never cropped). Source files live in content/vendor/backdrops/.
# Order is the BUILDER order. The stage alt describes the printed backdrop design, not the mock-up room.
BACKDROP_PHOTOS: dict[str, dict] = {
    "antique-white-wood": {"file": "AntiqueWhiteWood.jpg", "alt": "Whitewashed horizontal wood planks"},
    "elegant-lights-and-greenery": {
        "file": "ElegantLightsAndGreenery (1).jpg",
        "alt": "Sheer white curtain with strands of fairy lights and a garland of greenery along the top"},
    "gold-foil": {"file": "GoldFoil.jpg", "alt": "Textured metallic gold surface"},
    "red-rose-wall": {"file": "REDROSEWALL.jpg", "alt": "Wall of densely packed red roses"},
    "barn-door": {"file": "BarnDoor.jpg",
                  "alt": "Weathered grey barn doors with X-braced planks and iron hinges"},
    "earth-tone-portrait": {"file": "EarthTonePortrait.jpg",
                            "alt": "Mottled mauve and brown painted portrait canvas"},
    "emerald-watercolor": {"file": "EmeraldWatercolor.jpg",
                           "alt": "Deep emerald green watercolor wash with flecks of gold leaf"},
    "hedge": {"file": "Hedge.jpg", "alt": "Dense wall of small green leaves"},
    "light-rock-wall": {"file": "LIGHTROCKWALL.jpg", "alt": "Stacked wall of pale stone blocks"},
    "old-brick-wall": {"file": "OldBrickWall.jpg",
                       "alt": "Old brick wall with chipped white paint over red bricks"},
    "blue-lights": {"file": "Pillow_BlueLights.jpg", "alt": "Blue room lit by rows of glowing neon light bars"},
    "color-smoke": {"file": "COLORSMOKE.jpg",
                    "alt": "Swirls of pink, blue, yellow and orange ink smoke on white"},
    "floating-lights": {"file": "FloatingLights.jpg",
                        "alt": "Hanging light bulbs and golden bokeh lights against a dark night background"},
    "gold-light-bokeh": {"file": "GoldLightBokeh.jpg", "alt": "Golden light rays with sparkles and soft bokeh"},
    "luxury-marble-swirl": {"file": "LuxuryMarbleSwirl.jpg", "alt": "Pale blue marble swirl with gold leaf flecks"},
    "red-walkway": {"file": "RedWalkway.jpg",
                    "alt": "Red runway lined with spotlights shining toward a red backdrop"},
    "sweet-dream-bokeh": {"file": "SWEETDREAMBOKEH.jpg",
                          "alt": "Soft pale blue drapes with glowing yellow bokeh lights"},
    "an-antique-love": {
        "file": "AnAntiqueLove.jpg",
        "alt": "Marquee LOVE letters with glowing bulbs in front of a distressed brick wall and wooden floor"},
    "autumn-balloon-arch": {
        "file": "AutumnBalloonArch (1).jpg",
        "alt": "Arch of white balloons with gold leaves, string lights and pumpkins in front of a gold curtain"},
    "bohemian-wedding": {
        "file": "BohemianWedding (1).jpg",
        "alt": "Macramé hanging with pink and cream roses on a whitewashed brick wall"},
    "firefly-wedding-arch": {
        "file": "FIREFLYWEDDINGARCH (1).jpg",
        "alt": "Draped wedding arch under a tree with fairy lights and hanging lanterns at dusk"},
    "royal-blue-and-floral": {
        "file": "ROYALBLUEFLORAL.jpg",
        "alt": "Navy blue wall with a floral garland across the top and gold frames holding flowers"},
    "wedding-courtyard": {
        "file": "WEDDING COURTYARD.jpg",
        "alt": "Courtyard with hanging pink and purple flowers and white floral columns around a white floor"},
    "green-screen": {"file": "GreenScreen.jpg", "alt": "Plain chroma-key green screen"},
}
# Photos whose printed name banner is at the TOP LEFT and never meets the booth: no banner layer. Every other
# photo has the banner along the bottom and must have a BANNER_BOXES and a BANNER_CLIPS entry
# (validate_backdrop_photos fails the build otherwise).
NO_BANNER_IDS = frozenset({"autumn-balloon-arch", "bohemian-wedding", "elegant-lights-and-greenery",
                           "emerald-watercolor", "firefly-wedding-arch", "sweet-dream-bokeh"})
BANNER_BOXES: dict[str, list[float]] = {
    # Printed name banner that runs along the bottom of a mock-up, as [x0, y0, x1, y1] in % of the photo
    # (white banner shape plus its text; x0 is the bottom-left end of its slanted edge). Photos with the
    # banner at the top left are absent: it never meets the booth. Measured once from the originals.
    "an-antique-love": [24.6, 91.6, 100.0, 100.0],
    "antique-white-wood": [24.6, 91.5, 100.0, 100.0],
    "barn-door": [18.4, 91.5, 100.0, 100.0],
    "color-smoke": [29.2, 91.6, 100.0, 100.0],
    "earth-tone-portrait": [31.1, 91.6, 100.0, 100.0],
    "floating-lights": [33.9, 91.6, 100.0, 100.0],
    "gold-foil": [29.2, 91.6, 100.0, 100.0],
    "gold-light-bokeh": [29.2, 91.6, 100.0, 100.0],
    "green-screen": [13.6, 91.6, 100.0, 100.0],
    "hedge": [23.2, 91.6, 100.0, 100.0],
    "light-rock-wall": [19.3, 91.6, 100.0, 100.0],
    "luxury-marble-swirl": [18.8, 91.6, 100.0, 100.0],
    "old-brick-wall": [43.5, 91.6, 100.0, 100.0],
    "blue-lights": [43.5, 91.6, 100.0, 100.0],
    "red-rose-wall": [19.3, 91.6, 100.0, 100.0],
    "royal-blue-and-floral": [19.3, 91.6, 100.0, 100.0],
    "red-walkway": [27.0, 91.6, 100.0, 100.0],
    "wedding-courtyard": [12.6, 91.5, 100.0, 100.0],
}

# The banner box is a rectangle, but the banner itself has a slanted left edge; the floor left of that edge
# must not be drawn over the booth, so each layer is clipped to the real shape (CSS clip-path, in % of the box:
# bottom-left corner, top-left corner on the 45-degree edge, then the two right corners). Measured from the originals.
BANNER_CLIPS: dict[str, str] = {
    "an-antique-love": "polygon(0.1% 100%,10.4% 0,100% 0,100% 100%)",
    "antique-white-wood": "polygon(0.1% 100%,10.5% 0,100% 0,100% 100%)",
    "barn-door": "polygon(0.5% 100%,10.1% 0,100% 0,100% 100%)",
    "color-smoke": "polygon(0 100%,11.0% 0,100% 0,100% 100%)",
    "earth-tone-portrait": "polygon(0 100%,11.1% 0,100% 0,100% 100%)",
    "floating-lights": "polygon(0 100%,11.2% 0,100% 0,100% 100%)",
    "gold-foil": "polygon(0 100%,10.9% 0,100% 0,100% 100%)",
    "gold-light-bokeh": "polygon(0 100%,10.9% 0,100% 0,100% 100%)",
    "green-screen": "polygon(0.5% 100%,9.5% 0,100% 0,100% 100%)",
    "hedge": "polygon(0.2% 100%,10.3% 0,100% 0,100% 100%)",
    "light-rock-wall": "polygon(0.6% 100%,10.2% 0,100% 0,100% 100%)",
    "luxury-marble-swirl": "polygon(0 100%,10.4% 0,100% 0,100% 100%)",
    "old-brick-wall": "polygon(0 100%,13.1% 0,100% 0,100% 100%)",
    "blue-lights": "polygon(0 100%,14.0% 0,100% 0,100% 100%)",
    "red-rose-wall": "polygon(0.6% 100%,10.2% 0,100% 0,100% 100%)",
    "royal-blue-and-floral": "polygon(0.6% 100%,10.2% 0,100% 0,100% 100%)",
    "red-walkway": "polygon(0.1% 100%,10.7% 0,100% 0,100% 100%)",
    "wedding-courtyard": "polygon(0.5% 100%,9.5% 0,100% 0,100% 100%)",
}

for _id, _bp in BACKDROP_PHOTOS.items():
    IMAGES[f"backdrop-{_id}"] = ImageSource(f"backdrops/{_bp['file']}", (160, 320, 640, 960), ("jpg", "webp"),
                                            dir="vendor")
    PICTURES[f"backdrop-thumb-{_id}"] = PictureUse(f"backdrop-{_id}", "", "(min-width: 640px) 128px, 30vw",
                                                   "backdrop-thumb__img")
    PICTURES[f"backdrop-stage-{_id}"] = PictureUse(
        f"backdrop-{_id}", _bp["alt"], "(min-width: 1200px) 502px, (min-width: 900px) 42vw, 360px",
        "stage__photo-img", eager=True, priority=False)
    if _id in BANNER_BOXES:  # banner layer, drawn above the booth: same photo, cropped to the stored box
        _b = BANNER_BOXES[_id]
        _f = (_b[2] - _b[0]) / 100
        IMAGES[f"backdrop-banner-{_id}"] = ImageSource(
            f"backdrops/{_bp['file']}", (160, 320, 640, 960), ("jpg", "webp"), dir="vendor", box=tuple(_b))
        PICTURES[f"backdrop-banner-{_id}"] = PictureUse(
            f"backdrop-banner-{_id}", "",
            f"(min-width: 1200px) {round(502 * _f)}px, (min-width: 900px) {42 * _f:.1f}vw, {round(360 * _f)}px",
            "stage__banner-img", eager=True, priority=False)

OG_IMAGE = "hero-rooftop-1600.jpg"


# ---------------------------------------------------------------------------
# Pricing builder: every price and rule lives here. Integer dollars, JSON-serialisable (no tuples).
# Current prices are placeholders tuned so each package saves about 10% against the same options
# bought a la carte.
# ---------------------------------------------------------------------------
BACKDROP_LEVELS = ["bronze", "silver", "gold", "platinum"]  # ascending

_BACKDROP_TABLE = [  # (level, id, display name) in display order; every backdrop is $100 a la carte
    ("bronze", "antique-white-wood", "Antique White Wood"),
    ("bronze", "elegant-lights-and-greenery", "Elegant Lights & Greenery"),
    ("bronze", "gold-foil", "Gold Foil"),
    ("bronze", "red-rose-wall", "Red Rose Wall"),
    ("silver", "barn-door", "Barn Door"),
    ("silver", "earth-tone-portrait", "Earth Tone Portrait"),
    ("silver", "emerald-watercolor", "Emerald Watercolor"),
    ("silver", "hedge", "Hedge"),
    ("silver", "light-rock-wall", "Light Rock Wall"),
    ("silver", "old-brick-wall", "Old Brick Wall"),
    ("gold", "blue-lights", "Blue Lights"),
    ("gold", "color-smoke", "Color Smoke"),
    ("gold", "floating-lights", "Floating Lights"),
    ("gold", "gold-light-bokeh", "Gold Light Bokeh"),
    ("gold", "luxury-marble-swirl", "Luxury Marble Swirl"),
    ("gold", "red-walkway", "Red Walkway"),
    ("gold", "sweet-dream-bokeh", "Sweet Dream Bokeh"),
    ("platinum", "an-antique-love", "An Antique Love"),
    ("platinum", "autumn-balloon-arch", "Autumn Balloon Arch"),
    ("platinum", "bohemian-wedding", "Bohemian Wedding"),
    ("platinum", "firefly-wedding-arch", "Firefly Wedding Arch"),
    ("platinum", "royal-blue-and-floral", "Royal Blue & Floral"),
    ("platinum", "wedding-courtyard", "Wedding Courtyard"),
    ("platinum", "green-screen", "Green Screen"),
]

BUILDER = {
    "levels": BACKDROP_LEVELS,  # ascending; pricing.js uses this order for "backdrop within level"
    "hours": {"min": 2, "max": 6,
              "tiers": [{"first": 1, "last": 3, "per_hour": 100},
                        {"first": 4, "last": 6, "per_hour": 45}]},
    "backdrops": [{"id": "own", "label": "No backdrop (I'll provide my own)", "price": 0, "level": None,
                   "banner": None, "banner_clip": None}]
                 + [{"id": _id, "label": _name, "price": 100, "level": _lv, "banner": BANNER_BOXES.get(_id), "banner_clip": BANNER_CLIPS.get(_id)}
                    for _lv, _id, _name in _BACKDROP_TABLE],
    "own_backdrop_starts": ["custom", "your-booth"],  # R8: the only starts that offer backdrop "own"
    "overlays": [{"id": "standard", "label": "Standard Template", "price": 0},
                 {"id": "custom", "label": "Custom Photo Template", "price": 50},
                 {"id": "none", "label": "None", "price": 0},
                 {"id": "own", "label": "You Provide", "price": 0}],
    "overlay_choices": ["standard", "custom", "none"],  # default for custom + presets
    "photo": {"choices": [{"id": "photo", "label": "Photo"}, {"id": "gif", "label": "GIF"},
                          {"id": "boomerang", "label": "Boomerang"}, {"id": "video", "label": "Video"}],
              "free_up_to": 2, "surcharge": 100, "min": 1},
    "filters": {"label": "All 6 filters", "price": 120},
    "extras": [{"id": "live_gallery", "label": "Live gallery", "price": 0},
               {"id": "slideshow", "label": "Live slideshow gallery", "price": 50,
                "note": "Smart TV must be available"},
               {"id": "screens", "label": "Customized screens", "price": 100},
               {"id": "virtual_props", "label": "Virtual props", "price": 25},
               {"id": "survey", "label": "Survey mode", "price": 220}],
    "always_included": ["Receive photos by email or text"],
    "presets": [
        {"id": "bronze", "label": "Bronze", "price": 400, "backdrop_level": "bronze",
         "state": {"hours": 4, "backdrop": "antique-white-wood", "overlay": "standard",
                   "photo": ["photo", "gif"], "filters": False, "extras": ["live_gallery"]}},
        {"id": "silver", "label": "Silver", "price": 600, "backdrop_level": "silver",
         "state": {"hours": 4, "backdrop": "antique-white-wood", "overlay": "standard",
                   "photo": ["photo", "gif", "boomerang"], "filters": True, "extras": ["live_gallery"]}},
        {"id": "gold", "label": "Gold", "price": 800, "backdrop_level": "gold", "featured": True,
         "state": {"hours": 4, "backdrop": "antique-white-wood", "overlay": "custom",
                   "photo": ["photo", "gif", "boomerang", "video"], "filters": True,
                   "extras": ["live_gallery", "slideshow", "screens", "virtual_props"]}},
        {"id": "platinum", "label": "Platinum", "price": 1000, "backdrop_level": "platinum",
         "state": {"hours": 4, "backdrop": "antique-white-wood", "overlay": "custom",
                   "photo": ["photo", "gif", "boomerang", "video"], "filters": True,
                   "extras": ["live_gallery", "slideshow", "screens", "virtual_props", "survey"]}},
    ],
    "instant": [
        {"id": "ready-set-booth", "label": "Ready-Set-Booth", "price": 250, "included_hours": 2,
         "extra_hour_price": 45,
         "overlay_choices": ["standard", "custom", "none"],
         "overlay_labels": {"standard": "Standard Template (name on photo)"},
         "included": {"backdrop_level": "bronze", "backdrops": [], "overlay": "standard",
                      "photo": ["photo"], "extras": ["live_gallery"]},
         "state": {"hours": 2, "backdrop": "antique-white-wood", "overlay": "standard", "photo": ["photo"],
                   "filters": False, "extras": ["live_gallery"]}},
        {"id": "your-booth", "label": "YOUR Booth", "price": 150, "included_hours": 2,
         "extra_hour_price": 45,
         "overlay_choices": ["standard", "custom", "own"],
         "backdrop_labels": {"own": "You provide the backdrop"},
         "included": {"backdrop_level": None, "backdrops": ["own"], "overlay": "own",
                      "photo": ["photo"], "extras": ["live_gallery"]},
         "state": {"hours": 2, "backdrop": "own", "overlay": "own", "photo": ["photo"],
                   "filters": False, "extras": ["live_gallery"]}},
    ],
    "custom_start": {"hours": None, "backdrop": None, "overlay": "standard", "photo": [],
                     "filters": False, "extras": []},
}

# Card copy for the step-1 start cards. Items are str or [str, [sub, ...]].
_PHOTO_ALL = ["Photo", "Boomerang", "GIF", "Video"]
PACKAGE_CARDS = [
    {"id": "bronze", "title": "Bronze Package", "term": "4-hour rental", "items": [
        "Choice of 4 Bronze Level Backdrops", "Standard Template", "Receive Photos by Email or Text",
        ["Capture Types:", ["Photo", "GIF"]], "Live Gallery"]},
    {"id": "silver", "title": "Silver Package", "term": "4-hour rental", "items": [
        "Choice of Silver or Below Level Backdrop", "Standard Template", "Custom Live Gallery",
        ["Capture Types:", ["Photo", "GIF", "Boomerang"]], ["Filters", ["All 6 Filters"]]]},
    {"id": "gold", "title": "Gold Package", "term": "4-hour rental", "items": [
        "Choice of Gold or Below Level Backdrop", "Custom Photo Template", "Custom Live Gallery",
        "Live Slide Show Gallery (Smart TV must be Available)", "Customized Screens", "Virtual Props",
        ["Capture Types:", _PHOTO_ALL], ["Filters", ["All 6 Filters"]]]},
    {"id": "platinum", "title": "Platinum Package", "term": "4-hour rental", "items": [
        "Choice of Any Level Backdrop (Including Green Screen)", "Custom Photo Template", "Custom Live Gallery",
        "Live Slide Show Gallery (Smart TV must be Available)", "Customized Screens", "Virtual Props",
        "Survey Mode", ["Capture Types:", _PHOTO_ALL], ["Filters", ["All 6 Filters"]]]},
]
INSTANT_CARDS = [
    {"id": "ready-set-booth", "title": "Ready-Set-Booth", "lead": None, "groups": [
        {"intro": None, "items": [
            "Choice of any Bronze Level Backdrop", "2 Hour Rental", "Standard Template (name on photo)",
            "Receive Photos by Text & Email", ["Capture Types:", ["Photo"]], "Live Gallery"]}]},
    {"id": "your-booth", "title": "YOUR Booth", "lead": "This booth option is a drop-and-go DIY option.",
     "groups": [
         {"intro": "YOUR Booth includes:", "items": [
             "The Photo Booth being dropped off, set up, and torn down.", "2 Hour Rental",
             "Receive Photos by Text & Email", "Live Gallery"]},
         {"intro": "You provide:", "items": ["Backdrop", "Your own photo template"]}]},
]
