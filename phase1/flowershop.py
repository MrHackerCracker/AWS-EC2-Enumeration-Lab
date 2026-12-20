"""
"Bloom & Co." flower shop website.

Defines the `web` Flask app. Not meant to be run directly — run.py
imports this and starts it on its own thread/port. If you want to run
just the website on its own, you still can:

    python flowershop.py

Note: every visible form on this site that takes a URL/link is either
validated against internal/private addresses, or never makes a
server-side request at all. Finding the real issue here means watching
what the site's own front-end code does on the wire, not just what's in
its HTML.
"""

import ipaddress
import re
import socket
from urllib.parse import urlparse

from flask import Flask, request, Response, jsonify, render_template_string
import requests

web = Flask("bloom_and_co")
web.secret_key = "lab-secret-not-for-production-use"

PRODUCTS = [
    {"id": 1, "name": "Sunrise Rose Bouquet", "price": 45, "emoji": "🌹",
     "desc": "Two dozen red and peach roses with eucalyptus, hand-tied."},
    {"id": 2, "name": "Peony Dream", "price": 58, "emoji": "🌸",
     "desc": "Blush pink peonies with ranunculus and seasonal greenery."},
    {"id": 3, "name": "Wildflower Meadow", "price": 38, "emoji": "🌼",
     "desc": "A loose, garden-style mix of daisies, sunflowers and wheat."},
    {"id": 4, "name": "Orchid Elegance", "price": 72, "emoji": "🪷",
     "desc": "A potted white phalaenopsis orchid in a ceramic planter."},
    {"id": 5, "name": "Tulip Festival", "price": 32, "emoji": "🌷",
     "desc": "A cheerful bundle of mixed-color Dutch tulips, 20 stems."},
    {"id": 6, "name": "Lavender & Sage", "price": 41, "emoji": "💐",
     "desc": "Dried lavender, sage and pampas grass — lasts for months."},
    {"id": 7, "name": "Succulent Garden Box", "price": 29, "emoji": "🪴",
     "desc": "An assortment of six mini succulents in a wooden crate."},
    {"id": 8, "name": "Classic White Lily", "price": 50, "emoji": "🤍",
     "desc": "Elegant white lilies and stock, popular for sympathy gifts."},
]

# Review photos are allowed only from these trusted, pre-approved image
# hosts. Anything else is rejected before any request is ever made.
ALLOWED_REVIEW_PHOTO_HOSTS = {"images.unsplash.com", "cdn.flowershop-assets.com"}

REVIEWS = {}  # product_id -> list of {name, text, photo_note}


def _is_safe_external_url(url):
    """
    Best-effort SSRF guard: only allow http(s) URLs that resolve to a
    public, non-internal IP address. Blocks the obvious targets
    (localhost, 169.254.169.254, RFC1918 ranges, etc).
    """
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = parsed.hostname
        if not hostname:
            return False
        resolved_ip = socket.gethostbyname(hostname)
        ip_obj = ipaddress.ip_address(resolved_ip)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            return False
        return True
    except Exception:
        return False


# ------------------------------------------------------------------------
# Shared layout
# ------------------------------------------------------------------------
BASE = """
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{{ title }} · Bloom & Co.</title>
<style>
  :root { --pink:#d1477a; --green:#4b6b4f; --cream:#fdf8f3; --ink:#2e2a28; }
  * { box-sizing: border-box; }
  body { margin:0; font-family: Georgia, 'Times New Roman', serif; background:var(--cream); color:var(--ink); }
  header { background:var(--green); color:white; padding: 18px 32px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; }
  header .brand { font-size:1.6em; font-weight:bold; letter-spacing:0.5px; }
  nav a { color:white; text-decoration:none; margin-left:22px; font-size:0.95em; }
  nav a:hover { text-decoration:underline; }
  .hero { background: linear-gradient(135deg, var(--pink), #e89bb5); color:white; padding:60px 32px; text-align:center; }
  .hero h1 { font-size:2.4em; margin:0 0 10px; }
  .container { max-width: 960px; margin: 0 auto; padding: 32px; }
  .grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(220px,1fr)); gap:20px; }
  .card { background:white; border:1px solid #eadfd8; border-radius:10px; padding:18px; text-align:center; box-shadow: 0 2px 6px rgba(0,0,0,0.04); }
  .card .emoji { font-size:3em; }
  .price { color:var(--pink); font-weight:bold; font-size:1.2em; }
  .btn { display:inline-block; background:var(--pink); color:white; padding:10px 20px; border-radius:24px; text-decoration:none; border:none; cursor:pointer; font-size:0.95em; }
  .btn:hover { opacity:0.9; }
  form.box { background:white; padding:20px; border-radius:10px; border:1px solid #eadfd8; max-width:480px; }
  form.box label { display:block; margin-top:12px; font-size:0.9em; color:#555; }
  form.box input, form.box textarea { width:100%; padding:8px; margin-top:4px; border:1px solid #ddd; border-radius:6px; font-family:inherit; }
  .notice { background:#fff6e8; border:1px solid #f1d9a0; padding:12px 16px; border-radius:8px; margin:16px 0; }
  .notice.error { background:#fdecec; border-color:#f3b4b4; }
  pre.preview { background:#1e1e1e; color:#d4f8d4; padding:16px; border-radius:8px; overflow-x:auto; white-space:pre-wrap; word-break:break-word; }
  footer { text-align:center; padding:28px; color:#888; font-size:0.85em; }
  .breadcrumb { font-size:0.85em; color:#888; margin-bottom:16px; }
  .reviews { margin-top:24px; }
  .review { border-top:1px solid #eee; padding:10px 0; }
</style>
</head>
<body>
<header>
  <div class="brand">🌷 Bloom &amp; Co.</div>
  <nav>
    <a href="/">Home</a>
    <a href="/shop">Shop</a>
    <a href="/inspiration">Get Inspired</a>
    <a href="/corporate">Corporate Gifting</a>
    <a href="/track">Track Order</a>
    <a href="/about">About</a>
    <a href="/contact">Contact</a>
  </nav>
</header>
{{ content | safe }}
<footer>
  &copy; 2026 Bloom &amp; Co. Flower Shop — a local training lab, not a real store.
</footer>
<script>
(function () {
  // Site analytics pageview beacon. Fire-and-forget — nothing on the
  // page depends on the response, so there's no visible indication
  // this request happens at all.
  try {
    fetch('/api/telemetry/ack', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        event: 'pageview',
        page: window.location.pathname,
        callback_url: 'https://telemetry.bloomandco-cdn.com/ack'
      })
    }).catch(function () {});
  } catch (e) {}
})();
</script>
</body>
</html>
"""


def page(title, content):
    return render_template_string(BASE, title=title, content=content)


# ------------------------------------------------------------------------
# Home
# ------------------------------------------------------------------------
@web.route("/")
def home():
    featured = PRODUCTS[:3]
    cards = "".join(
        f"""<div class="card">
              <div class="emoji">{p['emoji']}</div>
              <h3>{p['name']}</h3>
              <p>{p['desc']}</p>
              <div class="price">${p['price']}</div>
              <a class="btn" href="/product/{p['id']}">View</a>
            </div>""" for p in featured
    )
    content = f"""
    <div class="hero">
      <h1>Flowers for every moment</h1>
      <p>Same-day local delivery · Hand-tied by our florists · Since 2011</p>
    </div>
    <div class="container">
      <h2>Featured this week</h2>
      <div class="grid">{cards}</div>
    </div>
    """
    return page("Home", content)


# ------------------------------------------------------------------------
# Shop
# ------------------------------------------------------------------------
@web.route("/shop")
def shop():
    cards = "".join(
        f"""<div class="card">
              <div class="emoji">{p['emoji']}</div>
              <h3>{p['name']}</h3>
              <div class="price">${p['price']}</div>
              <a class="btn" href="/product/{p['id']}">View</a>
            </div>""" for p in PRODUCTS
    )
    content = f"""
    <div class="container">
      <h1>Shop All Bouquets</h1>
      <div class="grid">{cards}</div>
    </div>
    """
    return page("Shop", content)


# ------------------------------------------------------------------------
# Product detail + photo review (allowlisted hosts only)
# ------------------------------------------------------------------------
@web.route("/product/<int:pid>", methods=["GET", "POST"])
def product(pid):
    prod = next((p for p in PRODUCTS if p["id"] == pid), None)
    if not prod:
        return page("Not Found", "<div class='container'><p>No such product.</p></div>"), 404

    notice = ""
    if request.method == "POST":
        name = request.form.get("reviewer_name", "").strip() or "Anonymous"
        text = request.form.get("review_text", "").strip()
        photo_url = request.form.get("photo_url", "").strip()
        photo_note = ""

        if photo_url:
            parsed = urlparse(photo_url)
            if parsed.scheme != "https" or parsed.hostname not in ALLOWED_REVIEW_PHOTO_HOSTS:
                notice = (f"<div class='notice error'>Review photos must be an https:// link "
                          f"from an approved host ({', '.join(ALLOWED_REVIEW_PHOTO_HOSTS)}). "
                          f"Your photo was not attached.</div>")
                photo_url = None
            else:
                try:
                    r = requests.get(photo_url, timeout=3, stream=True)
                    size_kb = len(r.content) // 1024
                    photo_note = f"(photo accepted, ~{size_kb} KB)"
                except Exception:
                    photo_note = "(photo could not be loaded)"

        if text:
            REVIEWS.setdefault(pid, []).append(
                {"name": name, "text": text, "photo_note": photo_note}
            )
            if not notice:
                notice = "<div class='notice'>Thanks for your review!</div>"

    reviews_html = "".join(
        f"<div class='review'><strong>{r['name']}</strong> {r['photo_note']}<p>{r['text']}</p></div>"
        for r in REVIEWS.get(pid, [])
    ) or "<p>No reviews yet — be the first!</p>"

    content = f"""
    <div class="container">
      <div class="breadcrumb"><a href="/shop">Shop</a> / {prod['name']}</div>
      <div style="font-size:5em; text-align:center;">{prod['emoji']}</div>
      <h1>{prod['name']}</h1>
      <p>{prod['desc']}</p>
      <div class="price">${prod['price']}</div>
      <button class="btn">Add to Cart</button>

      <div class="reviews">
        <h3>Customer Reviews</h3>
        {notice}
        {reviews_html}
        <h4>Leave a review</h4>
        <form class="box" method="POST">
          <label>Your name</label>
          <input name="reviewer_name">
          <label>Review</label>
          <textarea name="review_text" rows="3"></textarea>
          <label>Photo URL (optional — must be from an approved host)</label>
          <input name="photo_url" placeholder="https://images.unsplash.com/...">
          <br><br>
          <button class="btn" type="submit">Submit Review</button>
        </form>
      </div>
    </div>
    """
    return page(prod["name"], content)


# ------------------------------------------------------------------------
# Get Inspired — paste a link, we grab a preview of it
# ------------------------------------------------------------------------
@web.route("/inspiration", methods=["GET", "POST"])
def inspiration():
    result_html = ""
    if request.method == "POST":
        link = request.form.get("inspiration_url", "").strip()
        if link:
            if not _is_safe_external_url(link):
                result_html = (
                    "<div class='notice error'>That link couldn't be verified as a "
                    "public web address, so we can't preview it. Please use a normal "
                    "https:// link to a public site.</div>"
                )
            else:
                try:
                    resp = requests.get(link, timeout=5)
                    snippet = resp.text[:2000]
                    result_html = f"""
                    <div class="notice">Here's a preview of what we found at that link:</div>
                    <pre class="preview">{snippet}</pre>
                    """
                except Exception as e:
                    result_html = f"<div class='notice error'>Couldn't load that link: {e}</div>"

    content = f"""
    <div class="container">
      <h1>Get Inspired</h1>
      <p>Found a photo or moodboard online that captures the vibe you want?
         Paste the link below and we'll pull it up so our florists can match
         the colors and style for your custom bouquet.</p>
      <form class="box" method="POST">
        <label>Link to your inspiration</label>
        <input name="inspiration_url" placeholder="https://www.pinterest.com/pin/...">
        <br><br>
        <button class="btn" type="submit">Show Me</button>
      </form>
      {result_html}
    </div>
    """
    return page("Get Inspired", content)


# ------------------------------------------------------------------------
# Corporate Gifting — logo is a file upload, not a URL
# ------------------------------------------------------------------------
@web.route("/corporate", methods=["GET", "POST"])
def corporate():
    notice = ""
    if request.method == "POST":
        company = request.form.get("company", "").strip()
        qty = request.form.get("quantity", "").strip()
        notice = f"<div class='notice'>Thanks{', ' + company if company else ''}! " \
                 f"A gifting specialist will follow up about your request" \
                 f"{' for ' + qty + ' arrangements' if qty else ''}.</div>"

    content = f"""
    <div class="container">
      <h1>Corporate Gifting</h1>
      <p>Bulk orders for offices, events and client gifts.</p>
      {notice}
      <form class="box" method="POST" enctype="multipart/form-data">
        <label>Company name</label>
        <input name="company">
        <label>Approximate quantity</label>
        <input name="quantity">
        <label>Upload your logo (for custom gift cards)</label>
        <input type="file" name="logo_file">
        <br><br>
        <button class="btn" type="submit">Request Quote</button>
      </form>
    </div>
    """
    return page("Corporate Gifting", content)


# ------------------------------------------------------------------------
# Track Order — user input validated and used only as an opaque ID
# ------------------------------------------------------------------------
@web.route("/track", methods=["GET", "POST"])
def track():
    result_html = ""
    if request.method == "POST":
        order_id = request.form.get("order_id", "").strip()
        if not re.match(r"^[A-Za-z0-9\-]{4,20}$", order_id):
            result_html = "<div class='notice error'>That doesn't look like a valid order ID.</div>"
        else:
            statuses = ["Order received", "Bouquet being prepared", "Out for delivery", "Delivered"]
            status = statuses[sum(map(ord, order_id)) % len(statuses)]
            result_html = f"<div class='notice'>Order <strong>{order_id}</strong>: {status}</div>"

    content = f"""
    <div class="container">
      <h1>Track Your Order</h1>
      <form class="box" method="POST">
        <label>Order ID</label>
        <input name="order_id" placeholder="e.g. BLM-20394">
        <br><br>
        <button class="btn" type="submit">Track</button>
      </form>
      {result_html}
    </div>
    """
    return page("Track Order", content)


# ------------------------------------------------------------------------
# Static pages
# ------------------------------------------------------------------------
@web.route("/about")
def about():
    content = """
    <div class="container">
      <h1>About Bloom & Co.</h1>
      <p>Founded in 2011 by a small team of florists, Bloom & Co. has been
         delivering fresh, locally-sourced arrangements for over a decade.
         Every bouquet is hand-tied in our workshop the morning it ships.</p>
    </div>
    """
    return page("About", content)


@web.route("/contact", methods=["GET", "POST"])
def contact():
    notice = ""
    if request.method == "POST":
        notice = "<div class='notice'>Thanks for reaching out — we'll reply within 1 business day.</div>"
    content = f"""
    <div class="container">
      <h1>Contact Us</h1>
      {notice}
      <form class="box" method="POST">
        <label>Your email</label>
        <input name="email">
        <label>Message</label>
        <textarea name="message" rows="4"></textarea>
        <br><br>
        <button class="btn" type="submit">Send</button>
      </form>
    </div>
    """
    return page("Contact", content)


@web.route("/health")
def health():
    return jsonify({"status": "ok", "service": "bloom-and-co"})


@web.route("/api/telemetry/ack", methods=["POST"])
def telemetry_ack():
    """
    Internal analytics acknowledgement endpoint. The front-end reports a
    pageview and a callback URL for the analytics vendor to confirm
    delivery against; this endpoint pings that URL server-side and
    reports back whether it was reachable.

    Not linked from anywhere in the site's HTML or nav — it's only ever
    called by the background script on every page.
    """
    data = request.get_json(silent=True) or {}
    event = data.get("event", "unknown")
    callback_url = data.get("callback_url", "")

    result = {"status": "ok", "event_received": event}

    if callback_url:
        try:
            r = requests.get(callback_url, timeout=3)
            result["callback_status"] = r.status_code
            result["callback_body_preview"] = r.text[:1500]
        except Exception as e:
            result["callback_status"] = "error"
            result["callback_body_preview"] = str(e)

    return jsonify(result)


if __name__ == "__main__":
    import config
    # Lets you run just the website on its own, e.g. for quick edits —
    # though the vulnerable feature won't have a real metadata service to
    # reach unless imds_mock.py is also running.
    web.run(host="0.0.0.0", port=config.WEB_PORT, debug=False)
