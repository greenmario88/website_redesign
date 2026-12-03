"""Constants for the candidpixelsbooth.com content scraper."""

START_URL = "https://candidpixelsbooth.com/"
SITE_HOSTS = {"candidpixelsbooth.com", "www.candidpixelsbooth.com"}
CANONICAL_SITE_HOST = "candidpixelsbooth.com"
USER_AGENT = "SiteContentScraper/0.1 (+site-owner content export)"
REQUEST_TIMEOUT = (10, 30)  # connect, read seconds
MAX_RETRIES = 3  # connection errors, timeouts, 429, 5xx; backoff 1s, 2s, 4s; Retry-After honored (cap 30s)
DEFAULT_DELAY = 0.75  # seconds between requests to the site host
MEDIA_HOST_DELAY = 0.2  # seconds between requests to off-site media hosts
DEFAULT_MAX_PAGES = 300
MAX_MEDIA_BYTES = 200 * 1024 * 1024
TRACKING_PARAMS = {
    "fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid", "_ga",
    "igshid", "ref", "ref_src",
}  # plus any key starting with "utm_"
MEDIA_HOST_SUFFIXES = (
    "squarespace-cdn.com", "squarespace.com", "sqspcdn.com",
    "wixstatic.com", "wix.com", "parastorage.com",
    "wp.com",
    "shopify.com", "shopifycdn.com",
    "cloudfront.net", "googleusercontent.com", "ggpht.com",
    "cloudinary.com", "imgix.net", "smugmug.com", "pixieset.com",
)
VIDEO_HOST_SUFFIXES = (
    "youtube.com", "youtu.be", "youtube-nocookie.com", "vimeo.com",
    "wistia.com", "wistia.net",
)
SOCIAL_HOST_SUFFIXES = {
    "facebook.com": "facebook", "instagram.com": "instagram", "tiktok.com": "tiktok",
    "youtube.com": "youtube", "x.com": "x", "twitter.com": "x", "pinterest.com": "pinterest",
    "linkedin.com": "linkedin", "yelp.com": "yelp", "thebash.com": "thebash",
    "weddingwire.com": "weddingwire", "theknot.com": "theknot",
    "g.page": "google", "maps.app.goo.gl": "google",
}
