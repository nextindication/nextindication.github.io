# nextindication.com static site

B1 Clinical Lime Home, `/jobs`, `/thanks`, `/privacy` and a 404 page, with a Kit Free signup form on every page. No analytics, cookies or third-party scripts; fonts are self-hosted (SIL Open Font License). Status: **draft, not deployed**. Deploying, DNS changes and account creation need Gurjeev's go-live approval.

## Files

- `src/roles.csv`: the jobs list. One row per role: `posted` (YYYY-MM-DD), `title`, `company`, `location`, `pay` (blank = "Not published"), `url` (employer posting, https), `home_note`. A role with a `home_note` appears on Home under "This week's roles" (first four, newest first).
- `src/site.json`: Kit form ID, issue label, first-issue date, `last_checked`, `updated`, contact email.
- `src/style.css`, `src/assets/`: B1 styles, images and fonts.
- `build.py`: builds `dist/`. Role counts, the pay-range count and "All N roles" update automatically.
- `.github/workflows/deploy.yml`: on GitHub Pages, every push to `main` rebuilds and publishes.

## Weekly /jobs update (after each Tuesday issue)

1. In GitHub, open `src/roles.csv` → Edit. Add the new roles, delete closed ones, and move `home_note` text to this week's four picks.
2. In `src/site.json` set `last_checked` to the link-check date. Change `updated` only when roles were added, removed or edited (agent-readiness G7). Bump `issue_label`.
3. Commit to `main`. The site republishes in about a minute. Check `/jobs` on a phone.

Locally: `python3 build.py --preview` (noindex, preview banner, signup disabled) or `python3 build.py` (production; requires `kit_form_id`).

## Kit form hookup (once, before go-live)

1. In Kit: Grow → Landing Pages & Forms → create an **Inline** form named "nextindication.com". Settings → Incentive: keep double opt-in on. Settings → After subscribing: **Redirect to an external page** `https://nextindication.com/thanks/`.
2. Embed → HTML: copy the number from `action="https://app.kit.com/forms/<NUMBER>/subscriptions"` into `kit_form_id` in `src/site.json`. If Kit's action URL differs from that pattern, update `FORM_ACTION` in `build.py` to match.
3. Test with a controlled address after go-live: subscribe → `/thanks` → confirmation email → confirmed subscriber in Kit.
