"""Builder-time generator for Nouvelle Eventi landing images (fal.ai via Emergent Universal Key). Run: python gen_landing_images.py [slug ...]"""
import io
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv
from PIL import Image

load_dotenv("/app/backend/.env")
EMERGENT_LLM_KEY = os.environ["EMERGENT_LLM_KEY"]
# Fal Universal Key supports queue inference through Emergent proxy, not Platform APIs.
CONTROL_BASE = (os.environ.get("INTEGRATION_PROXY_URL") or "https://integrations.emergentagent.com").rstrip("/") + "/api/v1/fal"
PUBLIC_QUEUE_BASE = f"{CONTROL_BASE}/queue"
OUT = "/app/frontend/public/landing"
PHOTO = "fal-ai/flux-pro/v1.1-ultra"
VECTOR = "fal-ai/recraft/v3/text-to-image"
PALETTE = [{"r": 27, "g": 42, "b": 94}, {"r": 18, "g": 184, "b": 134}, {"r": 232, "g": 241, "b": 255}]
STYLE = ("clean modern flat vector illustration, single centered scene on a pure white background, rounded geometric shapes, "
         "navy blue and teal green with very light blue accents, consistent minimal icon-scene style, no text, no letters, no numbers. Scene: ")
PHOTO_SUFFIX = ", photorealistic editorial photography, cinematic, shallow depth of field, premium luxury mood, no text, no logos, no watermark"

JOBS = {
    "hero-guests-qr": (PHOTO, "Elegant guests in evening wear arriving at the candle-lit entrance of a historic Italian palazzo, a hostess in a dark navy suit scanning a QR code shown on a guest's smartphone, warm golden light, white flowers, joyful refined atmosphere, subjects on the right side, darker negative space on the left"),
    "sector-atelier-sposa": (PHOTO, "Luxury bridal atelier showroom, white wedding gowns on mannequins, a bride-to-be and her mother admiring a lace dress, soft natural window light, ivory and warm tones, emotional"),
    "sector-moda-showroom": (PHOTO, "Exclusive fashion showroom press day in Milan, minimalist space with clothing rails of refined garments, buyers and journalists chatting with champagne, soft daylight"),
    "sector-eventi-hospitality": (PHOTO, "Elegant gala dinner on a luxury hotel terrace at sunset, long tables with white flowers and candles, guests toasting, warm golden hour light, Tuscan hills in the background"),
    "feat-qr": (VECTOR, "a single large elegant digital invitation card with a big QR code, an open envelope and a small ribbon bow, no buildings, no people"),
    "feat-email-whatsapp": (VECTOR, "a smartphone with an email envelope and a chat speech bubble flying out of it"),
    "feat-personal-page": (VECTOR, "a smartphone showing a personal guest page with a big check mark confirmation and a small calendar"),
    "feat-sessions-waitlist": (VECTOR, "a clock with time slot blocks and a short queue of three stylized people waiting"),
    "feat-checkin": (VECTOR, "an elegant entrance gate with a QR scanner frame and a green check shield"),
    "feat-live-screen": (VECTOR, "a large wall display screen with live counter bars and a rising line chart with sparkles"),
    "feat-report-followup": (VECTOR, "a clipboard report with pie chart and bar chart, a small bell reminder and a checklist"),
    "feat-multibrand": (VECTOR, "three stacked browser windows each with a different color palette and abstract logo shape, connected to one central hub"),
}


def _headers(extra=None):
    h = {"Authorization": f"Bearer {EMERGENT_LLM_KEY}", "Content-Type": "application/json"}
    if os.environ.get("job_id"):
        h["X-App-ID"] = h["X-Job-ID"] = os.environ["job_id"]
    if os.environ.get("run_id"):
        h["X-Environment-ID"] = os.environ["run_id"]
    return {**h, **(extra or {})}


def _trusted(url):
    c, q = urlparse(url), urlparse(PUBLIC_QUEUE_BASE)
    if c.scheme != q.scheme or c.netloc != q.netloc or not c.path.startswith(q.path.rstrip("/") + "/"):
        raise RuntimeError("untrusted queue url")
    return url


def _get(url, deadline):
    delay = 1
    for attempt in range(5):
        try:
            return requests.get(url, headers=_headers(), timeout=min(60, max(1, deadline - time.monotonic())))
        except (requests.ConnectTimeout, requests.ReadTimeout, requests.ConnectionError):
            if attempt == 4:
                raise
            time.sleep(delay)
            delay *= 2


def run(endpoint, payload, timeout=600):
    r = requests.post(f"{CONTROL_BASE}/proxy", headers=_headers({"X-Fal-Target-Url": f"https://queue.fal.run/{endpoint}"}), json=payload, timeout=60)
    if r.status_code == 402:
        raise RuntimeError("Insufficient Universal Key credits")
    r.raise_for_status()
    sub = r.json()
    status_url, response_url = _trusted(sub["status_url"]), _trusted(sub["response_url"])
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        s = _get(status_url, deadline)
        s.raise_for_status()
        st = (s.json().get("status") or "").upper()
        if st in ("COMPLETED", "OK"):
            res = _get(response_url, deadline)
            res.raise_for_status()
            return res.json()
        if st in ("FAILED", "CANCELLED", "CANCELED", "ERROR"):
            raise RuntimeError(st)
        time.sleep(2)
    raise RuntimeError("timeout")


def generate(slug):
    endpoint, prompt = JOBS[slug]
    if endpoint == PHOTO:
        payload = {"prompt": prompt + PHOTO_SUFFIX, "aspect_ratio": "3:2", "num_images": 1, "output_format": "jpeg", "safety_tolerance": "2"}
    else:
        payload = {"prompt": STYLE + prompt, "style": "vector_illustration", "image_size": "square_hd", "colors": PALETTE}
    result = run(endpoint, payload)
    url = result["images"][0]["url"]
    raw = requests.get(url, timeout=120).content
    if raw.lstrip()[:5] in (b"<svg ", b"<?xml") or b"<svg" in raw[:400]:
        import cairosvg
        raw = cairosvg.svg2png(bytestring=raw, output_width=1024, output_height=1024, background_color="white")
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    if endpoint == PHOTO:
        img.thumbnail((1920, 1920), Image.LANCZOS)
        img.save(f"{OUT}/{slug}.webp", "WEBP", quality=74, method=6)
        small = img.copy()
        small.thumbnail((900, 900), Image.LANCZOS)
        small.save(f"{OUT}/{slug}-sm.webp", "WEBP", quality=70, method=6)
    else:
        img.thumbnail((640, 640), Image.LANCZOS)
        img.save(f"{OUT}/{slug}.webp", "WEBP", quality=82, method=6)
    return slug, img.size


if __name__ == "__main__":
    slugs = sys.argv[1:] or list(JOBS)
    with ThreadPoolExecutor(max_workers=6) as ex:
        for fut in [ex.submit(generate, s) for s in slugs]:
            try:
                print("OK", *fut.result(), flush=True)
            except Exception as e:  # report and continue
                print("FAIL", e, flush=True)
