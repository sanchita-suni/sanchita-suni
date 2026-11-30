"""Updates the marked sections of the profile README.

python update_readme.py idea    -> adds the approved idea from the triggering issue
python update_readme.py devto   -> refreshes the latest Dev.to posts
"""
import json, os, re, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
IDEAS = ROOT / "data" / "ideas.json"
DEVTO_USER = "sanchita_sunil"


def replace_block(text, tag, body):
    pattern = re.compile(rf"(<!-- {tag}:START -->)(.*?)(<!-- {tag}:END -->)", re.S)
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", text)


def clean(s, limit):
    s = re.sub(r"<[^>]*>", "", s or "")            # no HTML
    s = re.sub(r"[`*_\[\]()#>|~!]", "", s)          # no markdown tricks
    s = " ".join(s.split())
    return (s[: limit - 1] + "…") if len(s) > limit else s


def field(body, label):
    m = re.search(rf"### {re.escape(label)}\s*\n+(.*?)(?=\n### |\Z)", body or "", re.S)
    v = m.group(1).strip() if m else ""
    return "" if v == "_No response_" else v


def add_idea():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    issue = event["issue"]
    idea = clean(field(issue["body"], "Your idea"), 160)
    who = clean(field(issue["body"], "Who should I credit?"), 40) or f"@{issue['user']['login']}"
    if not idea:
        sys.exit("No idea text found")
    ideas = json.loads(IDEAS.read_text()) if IDEAS.exists() else []
    ideas.insert(0, {"idea": idea, "who": who, "issue": issue["html_url"],
                     "date": datetime.now(timezone.utc).strftime("%b %Y")})
    IDEAS.parent.mkdir(exist_ok=True)
    IDEAS.write_text(json.dumps(ideas, indent=2, ensure_ascii=False))
    lines = [f"> 💡 **{i['idea']}**<br><sub>from {i['who']}, {i['date']} · [thread]({i['issue']})</sub>\n"
             for i in ideas[:5]]
    n = len(ideas)
    lines.append(f"<sub>{n} idea{'' if n == 1 else 's'} in the box so far.</sub>")
    README.write_text(replace_block(README.read_text(), "IDEAS", "\n".join(lines)))


def devto():
    url = f"https://dev.to/api/articles?username={DEVTO_USER}&per_page=3"
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme"})
    posts = json.loads(urllib.request.urlopen(req, timeout=20).read())
    lines = [f"- [{clean(p['title'], 100)}]({p['url']}) <sub>{p['readable_publish_date']}</sub>" for p in posts]
    README.write_text(replace_block(README.read_text(), "DEVTO", "\n".join(lines) or "*Coming soon.*"))


if __name__ == "__main__":
    {"idea": add_idea, "devto": devto}[sys.argv[1]]()
