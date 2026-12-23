#!/usr/bin/env python3
"""Build the Next Indication static site from src/ into dist/.

  python3 build.py            production build (needs kit_form_id in src/site.json)
  python3 build.py --preview  private preview: noindex, preview banner, signup not submitted
  python3 build.py --test     test deploy (nextindication.github.io): noindex, test banner, signup live

Weekly update: edit src/roles.csv (and the dates in src/site.json), then build.
Standard library only.
"""
import csv
import json
import shutil
import sys
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC, DIST = ROOT / "src", ROOT / "dist"
PREVIEW = "--preview" in sys.argv
TEST = "--test" in sys.argv

site = json.loads((SRC / "site.json").read_text())
FORM_ID = str(site.get("kit_form_id") or "").strip()
if not PREVIEW and not FORM_ID.isdigit():
    sys.exit("Set kit_form_id in src/site.json (the number from Kit's form embed code) before a production build.")
FORM_ACTION = f"https://app.kit.com/forms/{FORM_ID}/subscriptions" if FORM_ID and not PREVIEW else ""
DOMAIN = site["domain"]


def day(iso):
    d = date.fromisoformat(iso)
    return d, f"{d:%b} {d.day}", f"{d:%B} {d.day}, {d.year}"


with open(SRC / "roles.csv", newline="") as f:
    roles = [r for r in csv.DictReader(f) if r["title"].strip()]
roles.sort(key=lambda r: r["posted"], reverse=True)
for r in roles:
    for k in ("title", "company", "location", "url"):
        if not r[k].strip():
            sys.exit(f"roles.csv: missing {k} in row {r}")
    if not r["url"].startswith("https://"):
        sys.exit(f"roles.csv: url must start with https:// ({r['url']})")
    day(r["posted"])  # validates the date

featured = [r for r in roles if r["home_note"].strip()][:4]
paid = sum(1 for r in roles if r["pay"].strip())
n = len(roles)
_, _, checked_long = day(site["last_checked"])
_, _, updated_long = day(site["updated"])


def link(root, path):
    """Clean URLs live; explicit index.html in preview so it also opens from disk."""
    if path == "":
        return (root or "./") + ("index.html" if PREVIEW else "")
    return f"{root}{path}/" + ("index.html" if PREVIEW else "")


def signup_form(form_id=None):
    attrs = f' id="{form_id}"' if form_id else ""
    if FORM_ACTION:
        attrs += f' action="{FORM_ACTION}" method="post"'
    else:
        attrs += ' data-preview="1"'
    return f"""<form class="signup"{attrs}>
    <div class="entry"><input type="email" name="email_address" aria-label="Email address" autocomplete="email" placeholder="Your email address" required>
     <button class="button" type="submit">Subscribe free</button></div>
    <output hidden role="status"></output>
   </form>"""


PREVIEW_JS = """<script>
document.querySelectorAll('form[data-preview]').forEach(function (f) {
  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var o = f.querySelector('output');
    o.textContent = 'Preview only. Your email has not been submitted.';
    o.hidden = false;
  });
});
</script>"""


def page(root, path, title, description, body, index=True):
    canonical = f"https://{DOMAIN}/{path + '/' if path else ''}"
    robots = '<meta name="robots" content="noindex">' if (PREVIEW or TEST or not index) else ""
    bar = ('<div class="preview-bar">Private preview. Not live. Signup is not connected.</div>' if PREVIEW else
           '<div class="preview-bar">Test site. Not launched yet.</div>' if TEST else "")
    nav = f'<a href="{link(root, "jobs")}">Jobs</a><a href="{link(root, "")}#about">About</a>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
{robots}
<link rel="canonical" href="{canonical}">
<link rel="icon" href="{root}assets/favicon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Next Indication">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="https://{DOMAIN}/assets/thumbnail.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="{root}assets/fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}style.css">
</head>
<body>
{bar}
<header class="wrap">
  <a class="brand" href="{link(root, "")}"><img src="{root}assets/wordmark.png" width="1160" height="168" alt="Next Indication"></a>
  <nav aria-label="Main">{nav}</nav>
  <details><summary aria-label="Navigation menu"><span></span></summary><nav aria-label="Mobile" onclick="this.parentElement.open=false">{nav}</nav></details>
  <a class="button" href="#subscribe">Subscribe</a>
</header>
<main>
{body}
</main>
<footer class="wrap">
  <span>© {date.today().year} Next Indication</span>
  <a href="{link(root, "jobs")}">Jobs</a>
  <a href="{link(root, "privacy")}">Privacy</a>
  <a href="mailto:{site["contact_email"]}">Contact</a>
</footer>
{PREVIEW_JS if not FORM_ACTION else ""}
</body>
</html>
"""


def pay_html(r, missing):
    return f'<strong class="pay">{escape(r["pay"])}</strong>' if r["pay"].strip() else f'<span class="unknown">{missing}</span>'


def home():
    root = ""
    cards = "\n".join(
        f"""  <article class="role">
  <h3><a href="{escape(r["url"])}">{escape(r["title"])}<span class="out" aria-hidden="true">&nbsp;↗</span></a></h3>
  <p class="meta"><time datetime="{r["posted"]}">Posted {day(r["posted"])[1]}</time> · <strong>{escape(r["company"])}</strong> · {escape(r["location"])} · {pay_html(r, "Pay not posted")}</p>
  <p class="note">{escape(r["home_note"])}</p>
  </article>"""
        for r in featured
    )
    body = f"""<section class="mast">
 <div class="wrap hero">
  <div>
   <p class="eyebrow"><span aria-hidden="true">■</span> Jobs brief <b>/</b> {escape(site["issue_label"])}</p>
   <h1>Who’s hiring in<br><em>pharma &amp; biotech?</em></h1>
   <p class="lead">Get hand-checked product, data and digital jobs in your inbox every <span>Tuesday morning (ET).</span></p>
   {signup_form("subscribe")}
   <p class="small">First issue {escape(site["first_issue"])}. Unsubscribe anytime.</p>
  </div>
  <picture>
   <source media="(max-width:760px)" srcset="{root}assets/hero-mobile.jpg" width="1170" height="480">
   <img src="{root}assets/hero.jpg" width="1100" height="949" alt="">
  </picture>
 </div>
</section>
<section class="wrap strip" aria-label="Inside the newsletter">
 <div><h2><span>{n}</span> Roles checked</h2><p>Each links to the employer’s posting.</p></div>
 <div><h2><span>{paid}</span> Pay ranges</h2><p>We include pay whenever it’s listed.</p></div>
 <div><h2><span>TUE</span> Weekly brief</h2><p>Every Tuesday morning (ET). First issue Jan 5.</p></div>
</section>
<div class="wrap digest">
 <section id="jobs">
  <div class="rowhead"><h2>This week’s roles</h2><a class="more" href="{link(root, "jobs")}">All {n} roles →</a></div>
{cards}
 </section>
 <section id="about">
  <h2>About the letter</h2>
  <div>
   <p>We read each posting for the details that help you decide whether to apply, from pay to onsite requirements. We’re independent of the employers we cover.</p>
   <p class="signature">the Next Indication team</p>
  </div>
 </section>
</div>"""
    return page(root, "", "Next Indication | Product, data and digital jobs in pharma and biotech.",
                f"Product, data and digital jobs in pharma and biotech. Every Tuesday morning (ET). First issue {site['first_issue']}.", body)


def cta(root, form_id=None):
    return f"""<section class="cta">
 <div class="wrap">
  <h2>Get the new roles by email every Tuesday.</h2>
  <div>{signup_form(form_id)}
   <p class="small">Free. First issue {escape(site["first_issue"])}. Unsubscribe anytime.</p></div>
 </div>
</section>"""


def jobs():
    root = "../"
    rows = "\n".join(
        f"""   <tr>
    <td class="posted"><time datetime="{r["posted"]}">{day(r["posted"])[1]}</time></td>
    <td class="role-title"><a href="{escape(r["url"])}">{escape(r["title"])}<span class="out" aria-hidden="true">&nbsp;↗</span></a></td>
    <td class="company">{escape(r["company"])}</td>
    <td class="loc">{escape(r["location"])}</td>
    <td class="paycell">{pay_html(r, "Not published")}</td>
   </tr>"""
        for r in roles
    )
    body = f"""<section class="mast">
 <div class="wrap hero solo">
  <div>
   <p class="eyebrow"><span aria-hidden="true">■</span> Jobs board <b>/</b> {n} roles</p>
   <h1>Product, data and digital roles in <em>pharma &amp; biotech</em></h1>
   <p class="lead">Open product, data and digital roles at pharma and biotech companies, with the date each was posted. We check every link before listing it. Links go to the employer’s own posting, and we are not affiliated with these employers. Roles can close at any time.</p>
   <p class="lead">Last checked: {checked_long}. Updated {updated_long}. Subscribe below to get new roles by email every Tuesday morning ET, starting January 5, 2027.</p>
   {signup_form("subscribe")}
  </div>
 </div>
</section>
<div class="wrap board">
 <div class="rowhead"><h2>All {n} roles</h2></div>
 <p class="checked">Posted dates are the employer’s posting dates. Pay is shown only where the employer published it.</p>
 <table class="roles">
  <thead><tr><th scope="col">Posted</th><th scope="col">Role</th><th scope="col">Company</th><th scope="col">Location</th><th scope="col">Pay</th></tr></thead>
  <tbody>
{rows}
  </tbody>
 </table>
</div>
{cta(root)}"""
    return page(root, "jobs", "Jobs board: product, data and digital roles in pharma and biotech | Next Indication",
                f"{n} open product, data and digital roles at pharma and biotech companies, with posting dates and pay where published. Updated {updated_long}.", body)


def simple(path, title, inner, index=True):
    root = "../" if path else ""
    return page(root, path, f"{title} | Next Indication", title, f'<div class="wrap prose">{inner}</div>\n{cta(root, "subscribe")}', index)


THANKS = """<h1>Check your inbox.</h1>
<p>We just sent a confirmation email. Click the button in it to start getting Next Indication every Tuesday morning (ET).</p>
<p>Not there in a minute or two? Check your spam or promotions folder.</p>"""

PRIVACY = f"""<h1>Privacy</h1>
<p>Updated {updated_long}.</p>
<h2>What we collect</h2>
<p>If you subscribe, we collect your email address and keep it with our email provider, Kit, so we can send you the newsletter. Kit may record whether emails are delivered and opened.</p>
<h2>This website</h2>
<p>This site uses no analytics, ads or tracking cookies, and loads no third-party scripts. The signup form sends your email address to Kit.</p>
<h2>Your choices</h2>
<p>Every email has an unsubscribe link. To have your email address deleted, write to <a href="mailto:{site["contact_email"]}">{site["contact_email"]}</a>.</p>
<p>We don’t sell or share subscriber lists. Job links go to employers’ own sites, which have their own policies.</p>"""

CONFIRMED = f"""<h1>You’re subscribed.</h1>
<p>Thanks for confirming. The first issue of Next Indication arrives {escape(site["first_issue"])}, and then every Tuesday morning (ET).</p>
<p>Until then, browse the <a href="/jobs/">jobs board</a>. Add {site["contact_email"]} to your contacts so the email lands in your inbox.</p>"""

NOT_FOUND = f"""<h1>Page not found.</h1>
<p>That page doesn’t exist or has moved. Try the <a href="/jobs/">jobs board</a> or the <a href="/">home page</a>.</p>"""


def write(rel, text):
    p = DIST / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


if DIST.exists():
    shutil.rmtree(DIST)
shutil.copytree(SRC / "assets", DIST / "assets")
shutil.copy(SRC / "style.css", DIST / "style.css")
write("index.html", home())
write("jobs/index.html", jobs())
write("thanks/index.html", simple("thanks", "Check your inbox", THANKS, index=False))
write("privacy/index.html", simple("privacy", "Privacy", PRIVACY))
write("404.html", page("/", "404", "Page not found | Next Indication", "Page not found.", f'<div class="wrap prose">{NOT_FOUND}</div>\n{cta("/", "subscribe")}', index=False))
write("confirmed/index.html", simple("confirmed", "You’re subscribed", CONFIRMED, index=False))
if PREVIEW or TEST:
    write("robots.txt", "User-agent: *\nDisallow: /\n")
else:
    write("CNAME", DOMAIN + "\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: https://{DOMAIN}/sitemap.xml\n")
    urls = "".join(f"<url><loc>https://{DOMAIN}/{p}</loc><lastmod>{site['updated']}</lastmod></url>" for p in ("", "jobs/", "privacy/"))
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')

print(f"Built {'PREVIEW' if PREVIEW else 'TEST' if TEST else 'production'} site in dist/: {n} roles, {paid} with pay, {len(featured)} on Home"
      + ("" if FORM_ACTION else ", signup NOT connected (no kit_form_id)"))
