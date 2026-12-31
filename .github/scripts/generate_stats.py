from datetime import datetime
import html
import json
import os
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "MohammadAdeli13")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def fetch_stats():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "github-profile-stats-generator",
        },
    )
    with urllib.request.urlopen(req) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def build_stats_svg(user):
    repos = user["repositories"]["nodes"]
    total_repos = user["repositories"]["totalCount"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    followers = user["followers"]["totalCount"]

    contrib = user["contributionsCollection"]
    commits = contrib["totalCommitContributions"]
    prs = contrib["totalPullRequestContributions"]

    lang_sizes = {}
    lang_colors = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or "#818cf8"
            lang_sizes[name] = lang_sizes.get(name, 0) + edge["size"]
            lang_colors[name] = color

    top_langs = sorted(lang_sizes.items(), key=lambda x: x[1], reverse=True)[:6]
    total_bytes = sum(size for _, size in top_langs)

    bar_segments = []
    legend_items = []
    if total_bytes > 0:
        curr_x = 456.0
        for idx, (name, size) in enumerate(top_langs):
            pct = (size / total_bytes) * 100
            seg_w = (size / total_bytes) * 358.0
            color = lang_colors[name]
            bar_segments.append(
                f'<rect x="{curr_x:.2f}" y="86" width="{seg_w:.2f}" height="16" fill="{color}" />'
            )
            curr_x += seg_w

            col = idx % 2
            row = idx // 2
            lx = 456 + col * 188
            ly = 142 + row * 44
            display_name = name if len(name) <= 11 else f"{name[:10]}…"
            safe_name = html.escape(display_name)
            legend_items.append(
                f'<circle cx="{lx + 6}" cy="{ly - 5}" r="6" fill="{color}" />'
                f'<text x="{lx + 20}" y="{ly}" fill="#e2e8f0" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', sans-serif" font-size="17" font-weight="500">{safe_name}</text>'
                f'<text x="{lx + 170}" y="{ly}" text-anchor="end" fill="#94a3b8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="15">{pct:.1f}%</text>'
            )
    else:
        legend_items.append(
            '<text x="456" y="150" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="16">No language data available</text>'
        )

    rows = [
        ("Commits (Last Year)", f"{commits:,}"),
        ("Pull Requests", f"{prs:,}"),
        ("Repositories", f"{total_repos:,}"),
        ("Stars / Followers", f"{total_stars:,} / {followers:,}"),
    ]

    stat_rows_svg = []
    for i, (label, value) in enumerate(rows):
        y = 102 + i * 44
        stat_rows_svg.append(
            f'<text x="26" y="{y}" fill="#94a3b8" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', sans-serif" font-size="19">{label}</text>'
            f'<text x="384" y="{y}" text-anchor="end" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="20" font-weight="700">{value}</text>'
        )
        if i < len(rows) - 1:
            stat_rows_svg.append(
                f'<line x1="26" y1="{y + 15}" x2="384" y2="{y + 15}" stroke="#1e293b" stroke-width="1" />'
            )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 266" width="840" height="266">
  <defs>
    <linearGradient id="cardBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0b1120" />
      <stop offset="100%" stop-color="#0f172a" />
    </linearGradient>
    <linearGradient id="accent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8" />
      <stop offset="100%" stop-color="#818cf8" />
    </linearGradient>
    <clipPath id="barClip">
      <rect x="456" y="86" width="358" height="16" rx="8" ry="8" />
    </clipPath>
  </defs>

  <!-- Left Card: GitHub Overview -->
  <rect x="0.5" y="0.5" width="409" height="265" rx="16" fill="url(#cardBg)" stroke="#334155" stroke-opacity="0.7" />
  <text x="26" y="46" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="23" font-weight="700">GitHub Overview</text>
  <rect x="26" y="58" width="68" height="4" rx="2" fill="url(#accent)" />
  {''.join(stat_rows_svg)}

  <!-- Right Card: Top Languages -->
  <rect x="430.5" y="0.5" width="409" height="265" rx="16" fill="url(#cardBg)" stroke="#334155" stroke-opacity="0.7" />
  <text x="456" y="46" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="23" font-weight="700">Top Languages</text>
  <rect x="456" y="58" width="68" height="4" rx="2" fill="url(#accent)" />
  <rect x="456" y="86" width="358" height="16" rx="8" fill="#1e293b" />
  <g clip-path="url(#barClip)">
    {''.join(bar_segments)}
  </g>
  {''.join(legend_items)}
</svg>
"""


def monotone_spline_path(pts, y_min, y_max):
    n = len(pts)
    if n == 0:
        return ""
    if n == 1:
        return f"M {pts[0][0]:.2f},{pts[0][1]:.2f}"

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]

    m = [0.0] * n
    m[0] = d[0]
    m[-1] = d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            m[i] = 0.5 * (d[i - 1] + d[i])

    for i in range(n - 1):
        if d[i] == 0:
            m[i] = 0.0
            m[i + 1] = 0.0
        else:
            a = m[i] / d[i]
            b = m[i + 1] / d[i]
            h = (a * a + b * b) ** 0.5
            if h > 3.0:
                t = 3.0 / h
                m[i] = t * a * d[i]
                m[i + 1] = t * b * d[i]

    segs = [f"M {xs[0]:.2f},{ys[0]:.2f}"]
    for i in range(n - 1):
        dx = (xs[i + 1] - xs[i]) / 3.0
        c1x = xs[i] + dx
        c1y = max(y_min, min(y_max, ys[i] + m[i] * dx))
        c2x = xs[i + 1] - dx
        c2y = max(y_min, min(y_max, ys[i + 1] - m[i + 1] * dx))
        segs.append(
            f"C {c1x:.2f},{c1y:.2f} {c2x:.2f},{c2y:.2f} {xs[i + 1]:.2f},{ys[i + 1]:.2f}"
        )
    return " ".join(segs)


def build_activity_svg(user):
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    recent = days[-30:]

    total_30d = sum(d["contributionCount"] for d in recent)
    peak_count = max((d["contributionCount"] for d in recent), default=0)

    plot_left = 60.0
    plot_right = 806.0
    plot_top = 96.0
    plot_bottom = 258.0
    plot_w = plot_right - plot_left
    plot_h = plot_bottom - plot_top

    step_y = 1 if peak_count <= 4 else (peak_count + 3) // 4
    y_max = step_y * 4

    grid_svg = []
    for k in range(5):
        val = k * step_y
        y = plot_bottom - (val / y_max) * plot_h
        if k == 0:
            grid_svg.append(
                f'<line x1="{plot_left:.1f}" y1="{y:.2f}" x2="{plot_right:.1f}" y2="{y:.2f}" stroke="#334155" stroke-width="1.2" />'
            )
        else:
            grid_svg.append(
                f'<line x1="{plot_left:.1f}" y1="{y:.2f}" x2="{plot_right:.1f}" y2="{y:.2f}" stroke="#1e293b" stroke-width="1" stroke-dasharray="4 4" />'
            )
        grid_svg.append(
            f'<text x="48" y="{y + 5:.2f}" text-anchor="end" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14">{val}</text>'
        )

    n = len(recent)
    pts = []
    for i, d in enumerate(recent):
        x = plot_left + (i / max(1, n - 1)) * plot_w
        y = plot_bottom - (d["contributionCount"] / y_max) * plot_h
        pts.append((x, y))

    line_path = monotone_spline_path(pts, plot_top, plot_bottom)
    area_path = (
        f"{line_path} L {pts[-1][0]:.2f},{plot_bottom:.2f} L {pts[0][0]:.2f},{plot_bottom:.2f} Z"
        if pts
        else ""
    )

    dots_svg = []
    peak_marked = False
    for i, d in enumerate(recent):
        c = d["contributionCount"]
        if c <= 0:
            continue
        x, y = pts[i]
        if c == peak_count and not peak_marked:
            peak_marked = True
            dots_svg.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="11" fill="#c084fc" fill-opacity="0.24" />'
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5.5" fill="#c084fc" stroke="#f8fafc" stroke-width="2" />'
            )
        else:
            dots_svg.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.5" fill="#0f172a" stroke="#38bdf8" stroke-width="2" />'
            )

    x_labels_svg = []
    if n > 0:
        tick_indices = sorted(
            set(round(j * (n - 1) / 5) for j in range(6))
        )
        for idx in tick_indices:
            x = pts[idx][0]
            dt = datetime.strptime(recent[idx]["date"], "%Y-%m-%d").strftime("%b %d")
            anchor = "start" if idx == 0 else ("end" if idx == n - 1 else "middle")
            x_labels_svg.append(
                f'<text x="{x:.2f}" y="286" text-anchor="{anchor}" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14">{dt}</text>'
            )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 310" width="840" height="310">
  <defs>
    <linearGradient id="actBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0b1120" />
      <stop offset="100%" stop-color="#0f172a" />
    </linearGradient>
    <linearGradient id="actAccent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8" />
      <stop offset="55%" stop-color="#818cf8" />
      <stop offset="100%" stop-color="#c084fc" />
    </linearGradient>
    <linearGradient id="areaFill" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.36" />
      <stop offset="60%" stop-color="#818cf8" stop-opacity="0.12" />
      <stop offset="100%" stop-color="#818cf8" stop-opacity="0.0" />
    </linearGradient>
  </defs>

  <rect x="0.5" y="0.5" width="839" height="309" rx="16" fill="url(#actBg)" stroke="#334155" stroke-opacity="0.7" />

  <!-- Title -->
  <text x="28" y="45" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="22" font-weight="700">30-Day Activity</text>
  <rect x="28" y="57" width="68" height="4" rx="2" fill="url(#actAccent)" />

  <!-- Summary Pills -->
  <rect x="526" y="23" width="136" height="32" rx="16" fill="#1e293b" stroke="#334155" stroke-width="1" />
  <text x="594" y="44" text-anchor="middle" fill="#cbd5e1" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14">30d: <tspan fill="#38bdf8" font-weight="700">{total_30d}</tspan></text>

  <rect x="674" y="23" width="138" height="32" rx="16" fill="#1e293b" stroke="#334155" stroke-width="1" />
  <text x="743" y="44" text-anchor="middle" fill="#cbd5e1" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14">Peak: <tspan fill="#c084fc" font-weight="700">{peak_count}/d</tspan></text>

  <!-- Grid & Axes -->
  {''.join(grid_svg)}
  {''.join(x_labels_svg)}

  <!-- Area & Wave Curve -->
  <path d="{area_path}" fill="url(#areaFill)" />
  <path d="{line_path}" fill="none" stroke="url(#actAccent)" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" />

  <!-- Points -->
  {''.join(dots_svg)}
</svg>
"""


def write_section_headers():
    os.makedirs("assets", exist_ok=True)
    headers = [
        (
            "h-about",
            "About Me",
            '<path d="M7 6L2 10l5 4M13 6l5 4-5 4M11 4l-2 12" fill="none" stroke="{icon}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        (
            "h-stack",
            "Tech Stack",
            '<path d="M10 2L2 6l8 4 8-4-8-4zM2 10l8 4 8-4M2 14l8 4 8-4" fill="none" stroke="{icon}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        (
            "h-analytics",
            "GitHub Analytics",
            '<path d="M3 17h14M5 17v-5M10 17V7M15 17V3" fill="none" stroke="{icon}" stroke-width="2.2" stroke-linecap="round"/>',
        ),
        (
            "h-activity",
            "Contribution Activity",
            '<path d="M2 11h3l2.5-6 4 11 2.5-5H18" fill="none" stroke="{icon}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
    ]

    themes = {
        "dark": {"text": "#e6edf3", "icon": "#38bdf8"},
        "light": {"text": "#1f2328", "icon": "#0284c7"},
    }

    for slug, title, icon_path in headers:
        for mode, colors in themes.items():
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 38" width="320" height="38">
  <defs>
    <linearGradient id="hbar" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8" />
      <stop offset="100%" stop-color="#818cf8" />
    </linearGradient>
  </defs>
  <rect x="0" y="7" width="4.5" height="24" rx="2.25" fill="url(#hbar)" />
  <g transform="translate(14, 9)">
    {icon_path.format(icon=colors["icon"])}
  </g>
  <text x="44" y="26.5" fill="{colors["text"]}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="22" font-weight="700">{html.escape(title)}</text>
</svg>
"""
            with open(f"assets/{slug}-{mode}.svg", "w", encoding="utf-8") as f:
                f.write(svg)


if __name__ == "__main__":
    data = fetch_stats()
    with open("stats.svg", "w", encoding="utf-8") as f:
        f.write(build_stats_svg(data))
    with open("activity.svg", "w", encoding="utf-8") as f:
        f.write(build_activity_svg(data))
    write_section_headers()
