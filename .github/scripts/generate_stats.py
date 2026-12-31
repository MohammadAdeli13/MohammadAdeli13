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


def build_svg(user):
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


if __name__ == "__main__":
    data = fetch_stats()
    svg_content = build_svg(data)
    with open("stats.svg", "w", encoding="utf-8") as f:
        f.write(svg_content)
