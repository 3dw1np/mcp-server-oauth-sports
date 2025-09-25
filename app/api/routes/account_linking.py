from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.user import User
from app.services.strava_client import (
    get_recent_activities as svc_get_recent_activities,
    get_athlete as svc_get_athlete,
)

router = APIRouter()


@router.get("/enable", response_class=HTMLResponse)
async def enable_page() -> HTMLResponse:
    html = """
    <!doctype html>
    <html lang=\"en\">
    <head>
      <meta charset=\"utf-8\" />
      <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
      <title>Login | Strava OAuth</title>
      <style>
        body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; }
        .container { max-width: 560px; margin: 6rem auto; padding: 2rem; background: #111827; border-radius: 12px; box-shadow: 0 10px 30px rgba(0,0,0,.4); }
        h1 { margin-top: 0; font-size: 1.75rem; }
        .actions { display: flex; gap: 1rem; flex-wrap: wrap; margin: 1.5rem 0; }
        .btn { appearance: none; border: 0; border-radius: 10px; padding: .9rem 1.2rem; font-weight: 600; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: .6rem; }
        .btn-strava { background: #fc4c02; color: #fff; }
        .btn-primary { background: #2563eb; color: #fff; }
        .field { display: grid; gap: .4rem; margin: .9rem 0; }
        label { color: #cbd5e1; font-size: .95rem; }
        input { background: #0b1220; border: 1px solid #1f2937; color: #e5e7eb; border-radius: 8px; padding: .75rem .9rem; }
        .muted { color: #94a3b8; font-size: .9rem; }
      </style>
    </head>
    <body>
      <div class=\"container\"> 
        <h1>Welcome</h1>
        <p class=\"muted\">Connect your Strava account</p>
        <div class=\"actions\"> 
          <a class=\"btn btn-strava\" href=\"#\" onclick=\"openAuthorizePopup(event)\">🏃 Connect with Strava</a>
        </div>
      </div>
      <script>
        async function openAuthorizePopup(event) {
          try {
            const res = await fetch('/oauth/authorize');
            if (!res.ok) throw new Error('Failed to get authorize_url');
            const data = await res.json();
            const url = data.authorize_url || '';
            const w = window.open(url, 'stravaAuth', 'width=520,height=640,menubar=no,toolbar=no,location=no,status=no');
            if (!w) {
              alert('Please allow popups to continue to Strava authorization.');
              // Fallback: redirect current window
              window.location.href = url;
            }
          } catch (err) {
            alert('Error opening authorization: ' + (err && err.message ? err.message : String(err)));
          }
        }
      </script>
    </html>
    """
    return HTMLResponse(content=html)


@router.get("/activities", response_class=HTMLResponse)
async def activities_page(
    user_id: int | None = Query(None),
    limit: int = Query(10, ge=1, le=200),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    users: list[User] = db.query(User).order_by(User.email.asc()).all()
    selected: User | None = None
    if user_id is not None:
        selected = db.query(User).filter(User.id == user_id).first()
    elif users:
        selected = users[0]

    activities: list[dict] = []
    athlete: dict | None = None
    error_message: str | None = None
    if selected:
        if selected.provider == "strava" and selected.access_token:
            try:
                activities = await svc_get_recent_activities(db, selected, limit=limit)
                # also fetch athlete summary
                try:
                    athlete = await svc_get_athlete(db, selected)
                except Exception as e:
                    # don't block activities rendering; append note to error message
                    note = f" (athlete fetch failed: {e})"
                    error_message = (error_message or "") + note
            except Exception as e:
                error_message = f"Failed to load activities: {e}"
        else:
            error_message = "Selected user is not linked to Strava or missing access token. A valid access token is mandatory for Strava API authentication."

    # Build options for user select
    options_html = "".join(
        [
            f'<option value="{u.id}"' + (" selected" if selected and u.id == selected.id else "") + f'>#{u.id} • {u.email}</option>'
            for u in users
        ]
    )

    # Build activities list
    def fmt_float(m):
        try:
            return f"{float(m):.2f}"
        except Exception:
            return str(m)

    items_html_parts: list[str] = []
    for a in activities:
        name = a.get("name", "(no name)")
        aid = a.get("id", "-")
        distance_km = None
        if isinstance(a.get("distance"), (int, float)):
            distance_km = (a.get("distance") or 0) / 1000.0
        moving_time = a.get("moving_time")
        start_date = a.get("start_date_local") or a.get("start_date") or ""
        items_html_parts.append(
            """
            <li class="activity" data-activity-id="{aid}">
              <div class="title">{name}</div>
              <div class="meta">
                <span>ID: {aid}</span>
                <span>Distance: {distance} km</span>
                <span>Moving Time: {moving} s</span>
                <span>Start: {start}</span>
              </div>
            </li>
            """.format(
                name=str(name),
                aid=str(aid),
                distance=(fmt_float(distance_km) if distance_km is not None else "-"),
                moving=str(moving_time) if moving_time is not None else "-",
                start=str(start_date),
            )
        )
    items_html = "\n".join(items_html_parts) if items_html_parts else "<li class=\"muted\">No activities</li>"

    # Build error block separately to avoid escaping issues in format()
    error_message_str = str(error_message) if error_message is not None else ""
    error_block_html = f'<div class="error">{error_message_str}</div>' if error_message else ""

    # Build athlete summary block
    athlete_block_html = ""
    if athlete:
        a_id = athlete.get("id", "-")
        a_name = athlete.get("firstname", "") + " " + athlete.get("lastname", "")
        a_username = athlete.get("username", "")
        a_city = athlete.get("city", "")
        a_country = athlete.get("country", "")
        a_profile = athlete.get("profile", "")
        athlete_block_html = (
            """
            <div class="athlete">
              <div class="athlete-left">
                {avatar}
              </div>
              <div class="athlete-right">
                <div class="athlete-name">{name}</div>
                <div class="athlete-meta">ID: {id} • {username} • {city} {country}</div>
              </div>
            </div>
            """
        ).format(
            avatar=(f'<img alt="avatar" src="{a_profile}" style="width:48px;height:48px;border-radius:50%;object-fit:cover;border:1px solid #1f2937;" />' if a_profile else ""),
            name=(a_name.strip() or "(no name)"),
            id=str(a_id),
            username=(a_username or ""),
            city=(a_city or ""),
            country=(a_country or ""),
        )

    html = """
    <!doctype html>
    <html lang=\"en\">
    <head>
      <meta charset=\"utf-8\" />
      <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
      <title>Activities | Strava OAuth</title>
      <style>
        body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; }}
        .container {{ max-width: 860px; margin: 2rem auto; padding: 2rem; }}
        .panel {{ background: #111827; border-radius: 12px; box-shadow: 0 10px 30px rgba(0,0,0,.4); padding: 1.2rem 1.4rem; }}
        h1 {{ margin: 0 0 1rem; font-size: 1.5rem; }}
        .row {{ display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; }}
        select, input[type=number] {{ background: #0b1220; border: 1px solid #1f2937; color: #e5e7eb; border-radius: 8px; padding: .55rem .7rem; }}
        .btn {{ appearance: none; border: 0; border-radius: 10px; padding: .55rem .9rem; font-weight: 600; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: .6rem; background: #2563eb; color: #fff; }}
        ul.activities {{ list-style: none; padding: 0 0 0 5rem; margin: 1rem 0 0; display: grid; gap: .75rem; }}
        .activity {{ background: #0b1220; border: 1px solid #1f2937; border-radius: 10px; padding: .8rem .9rem; }}
        .title {{ font-weight: 600; }}
        .meta {{ color: #9ca3af; display: flex; gap: 1rem; flex-wrap: wrap; font-size: .9rem; margin-top: .35rem; }}
        .muted {{ color: #94a3b8; font-size: .95rem; }}
        .error {{ color: #fecaca; background: #7f1d1d; border: 1px solid #ef4444; padding: .5rem .75rem; border-radius: 8px; margin-top: .8rem; }}
        .athlete {{ display: grid; grid-template-columns: 56px 1fr; gap: .9rem; align-items: center; background: #0b1220; border: 1px solid #1f2937; border-radius: 10px; padding: .7rem .9rem; margin-top: 1rem; }}
        .athlete-name {{ font-weight: 700; }}
        .athlete-meta {{ color: #9ca3af; font-size: .9rem; margin-top: .2rem; }}
      </style>
    </head>
    <body>
      <div class=\"container\"> 
        <div class=\"panel\">
          <h1>Recent Activities</h1>
          <form method=\"get\" class=\"row\" action=\"/account-linking/activities\">
            <label>
              User
              <select name=\"user_id\" onchange=\"this.form.submit()\">
                {options}
              </select>
            </label>
            <label>
              Limit
              <input type=\"number\" name=\"limit\" min=\"1\" max=\"200\" value=\"{limit}\" />
            </label>
            <button class=\"btn\" type=\"submit\">Refresh</button>
          </form>
          {error_block}
          {athlete_block}
          <ul class="activities">
            {items}
          </ul>
        </div>
      </div>
      <script>
        (function() {{
          function renderDetails(container, data) {{
            // Basic set of details; tweak as needed or expand
            const fields = [
              ["Type", data.sport_type || data.type || "-"],
              ["Distance (km)", (typeof data.distance === "number" ? (data.distance / 1000).toFixed(2) : "-")],
              ["Elapsed Time (s)", data.elapsed_time != null ? String(data.elapsed_time) : "-"],
              ["Moving Time (s)", data.moving_time != null ? String(data.moving_time) : "-"],
              ["Elevation Gain (m)", data.total_elevation_gain != null ? String(data.total_elevation_gain) : "-"],
              ["Start Date", data.start_date_local || data.start_date || "-"],
              ["Average Speed (m/s)", data.average_speed != null ? String(data.average_speed) : "-"],
              ["Max Speed (m/s)", data.max_speed != null ? String(data.max_speed) : "-"],
            ];
            const rows = fields.map(([k, v]) => 
              "<div class=\\"row\\"><strong style=\\"width:180px;display:inline-block;\\">" + k + "</strong><span>" + v + "</span></div>"
            ).join("");
            container.innerHTML = [
              "<div class=\\"details-panel\\" style=\\"margin-top:.6rem;background:#0b1220;border:1px solid #1f2937;border-radius:8px;padding:.7rem .9rem\\">",
                rows,
              "</div>"
            ].join("");
          }}

          async function onTitleClick(e) {{
            const title = e.currentTarget;
            const li = title.closest(".activity");
            if (!li) return;
            const id = li.getAttribute("data-activity-id");
            if (!id) return;

            let details = li.querySelector(".details-panel");
            if (details) {{
              // toggle visibility
              const panel = details.closest(".details-wrap") || details;
              const isHidden = panel.style.display === "none";
              panel.style.display = isHidden ? "" : "none";
              return;
            }}

            // Create holder
            const wrap = document.createElement("div");
            wrap.className = "details-wrap";
            wrap.style.marginTop = ".4rem";
            li.appendChild(wrap);

            // Loading state
            wrap.innerHTML = "<div class=\\"details-panel\\" style=\\"margin-top:.6rem;background:#0b1220;border:1px solid #1f2937;border-radius:8px;padding:.7rem .9rem;color:#9ca3af;\\">Loading…</div>";

            try {{
              const res = await fetch("/strava/activities/" + encodeURIComponent(id));
              if (!res.ok) {{
                let text = await res.text().catch(() => "");
                throw new Error("HTTP " + res.status + ": " + text);
              }}
              const data = await res.json();
              wrap.innerHTML = ""; // clear
              const holder = document.createElement("div");
              wrap.appendChild(holder);
              renderDetails(holder, data);
            }} catch (err) {{
              wrap.innerHTML = "<div class=\\"details-panel\\" style=\\"margin-top:.6rem;background:#7f1d1d;border:1px solid #ef4444;border-radius:8px;padding:.7rem .9rem;color:#fecaca;\\">Failed to load details: " + (err && err.message ? err.message : String(err)) + "</div>";
            }}
          }}

          function init() {{
            const titles = document.querySelectorAll(".activities .activity .title");
            titles.forEach(t => {{
              t.style.cursor = "pointer";
              t.title = "Click to expand";
              t.addEventListener("click", onTitleClick);
            }});
          }}

          if (document.readyState === "loading") {{
            document.addEventListener("DOMContentLoaded", init);
          }} else {{
            init();
          }}
        }})();
      </script>
    </body>
    </html>
    """.format(
        options=options_html,
        limit=limit,
        error_block=error_block_html,
        athlete_block=athlete_block_html,
        items=items_html,
    )

    return HTMLResponse(content=html)
