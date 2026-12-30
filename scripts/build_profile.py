"""Scan your public, non-fork repos; write the tech-stack badges and a stats card."""
import base64, json, os, re, urllib.parse, urllib.request
from html import escape

USER = os.environ.get("GH_USER", "nytsoul")
API = "https://api.github.com"

# key -> (category, label, colour, logo)
L, F, B, M, D, A, W = ("Languages", "Frontend & UI", "Backend", "Mobile",
                       "Database & Cloud", "AI & Data", "Web3 & Payments")
def t(cat, label, colour, logo=""): return (cat, label, colour, logo)

LANGS = {
 "TypeScript": t(L,"TypeScript","3178C6","typescript"), "JavaScript": t(L,"JavaScript","F7DF1E","javascript"),
 "Python": t(L,"Python","3776AB","python"), "Java": t(L,"Java","ED8B00","openjdk"),
 "C": t(L,"C","A8B9CC","c"), "C++": t(L,"C++","00599C","cplusplus"), "C#": t(L,"C#","512BD4","dotnet"),
 "Dart": t(L,"Dart","0175C2","dart"), "Kotlin": t(L,"Kotlin","7F52FF","kotlin"), "Go": t(L,"Go","00ADD8","go"),
 "Rust": t(L,"Rust","000000","rust"), "Swift": t(L,"Swift","F05138","swift"), "Solidity": t(L,"Solidity","363636","solidity"),
 "PHP": t(L,"PHP","777BB4","php"), "HTML": t(L,"HTML5","E34F26","html5"), "CSS": t(L,"CSS","1572B6","css"),
}
# dependency name (package.json / requirements.txt / pyproject / pubspec) -> badge
DEPS = {
 "react": t(F,"React","20232A","react"), "next": t(F,"Next.js","000000","nextdotjs"),
 "vue": t(F,"Vue.js","4FC08D","vuedotjs"), "tailwindcss": t(F,"Tailwind","06B6D4","tailwindcss"),
 "bootstrap": t(F,"Bootstrap","7952B3","bootstrap"), "three": t(F,"Three.js","000000","threedotjs"),
 "framer-motion": t(F,"Framer Motion","0055FF","framer"), "gsap": t(F,"GSAP","88CE02","greensock"),
 "@tanstack/react-query": t(F,"TanStack Query","FF4154","reactquery"),
 "express": t(B,"Express","000000","express"), "fastapi": t(B,"FastAPI","009688","fastapi"),
 "flask": t(B,"Flask","000000","flask"), "django": t(B,"Django","092E20","django"),
 "prisma": t(B,"Prisma","2D3748","prisma"), "drizzle-orm": t(B,"Drizzle ORM","C5F74F","drizzle"),
 "sqlalchemy": t(B,"SQLAlchemy","D71F00","sqlalchemy"), "socket.io": t(B,"Socket.IO","010101","socketdotio"),
 "flutter": t(M,"Flutter","02569B","flutter"), "react-native": t(M,"React Native","20232A","react"),
 "electron": t(M,"Electron","47848F","electron"), "@capacitor/core": t(M,"Capacitor","119EFF","capacitor"),
 "pg": t(D,"PostgreSQL","4169E1","postgresql"), "psycopg2": t(D,"PostgreSQL","4169E1","postgresql"),
 "psycopg2-binary": t(D,"PostgreSQL","4169E1","postgresql"), "mongoose": t(D,"MongoDB","47A248","mongodb"),
 "mongodb": t(D,"MongoDB","47A248","mongodb"), "pymongo": t(D,"MongoDB","47A248","mongodb"),
 "mysql2": t(D,"MySQL","4479A1","mysql"), "@supabase/supabase-js": t(D,"Supabase","3FCF8E","supabase"),
 "supabase": t(D,"Supabase","3FCF8E","supabase"), "firebase": t(D,"Firebase","DD2C00","firebase"),
 "redis": t(D,"Redis","FF4438","redis"), "neo4j": t(D,"Neo4j","4581C3","neo4j"),
 "torch": t(A,"PyTorch","EE4C2C","pytorch"), "tensorflow": t(A,"TensorFlow","FF6F00","tensorflow"),
 "opencv-python": t(A,"OpenCV","5C3EE8","opencv"), "opencv-python-headless": t(A,"OpenCV","5C3EE8","opencv"),
 "scikit-learn": t(A,"scikit-learn","F7931E","scikitlearn"), "pandas": t(A,"Pandas","150458","pandas"),
 "numpy": t(A,"NumPy","013243","numpy"), "transformers": t(A,"Hugging Face","FFD21E","huggingface"),
 "@google/generative-ai": t(A,"Gemini API","4285F4","googlegemini"),
 "google-generativeai": t(A,"Gemini API","4285F4","googlegemini"),
 "openai": t(A,"OpenAI API","412991"), "anthropic": t(A,"Anthropic SDK","D97757","anthropic"),
 "@anthropic-ai/sdk": t(A,"Anthropic SDK","D97757","anthropic"),
 "ethers": t(W,"ethers.js","2535A0","ethers"), "web3": t(W,"web3.js","F16822","web3dotjs"),
 "viem": t(W,"viem","FFC517"), "wagmi": t(W,"wagmi","1C1B1F"),
 "stripe": t(W,"Stripe","635BFF","stripe"), "razorpay": t(W,"Razorpay","0C2451","razorpay"),
}
MANIFESTS = ("package.json", "requirements.txt", "pyproject.toml", "pubspec.yaml")

def get(path):
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json",
                                                      "User-Agent": "profile-builder"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def dep_names(filename, text):
    if filename == "package.json":
        try: data = json.loads(text)
        except ValueError: return set()
        return set(data.get("dependencies", {})) | set(data.get("devDependencies", {}))
    if filename == "requirements.txt":
        return {m.group(0).lower() for line in text.splitlines()
                if (m := re.match(r"[A-Za-z0-9_.\-]+", line.strip()))}
    if filename == "pubspec.yaml":
        return {"flutter"} if re.search(r"sdk:\s*flutter", text) else set()
    return {n.lower() for n in re.findall(r'^\s*"?([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*(?:[<>=~!^"]|$)', text, re.M)}

def repos():
    page = 1
    while batch := get(f"/users/{USER}/repos?per_page=100&type=owner&page={page}"):
        yield from (r for r in batch if not r["fork"] and r["name"].lower() != USER.lower())
        page += 1

def badge(cat, label, colour, logo):
    name = urllib.parse.quote(label.replace("-", "--"), safe="")
    text = "black" if colour in ("F7DF1E", "C5F74F", "FFD21E", "FFC517", "A8B9CC", "88CE02") else "white"
    extra = f"&logo={logo}&logoColor={text}" if logo else ""
    return f'<img src="https://img.shields.io/badge/{name}-{colour}?style=flat-square{extra}" alt="{escape(label)}"/>'

def stats_svg(count, stars, sizes):
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:6]
    rows = "".join(
        f'<text x="40" y="{128+i*30}">{escape(n)}</text>'
        f'<rect x="200" y="{117+i*30}" width="420" height="10" fill="#3a2e1f"/>'
        f'<rect x="200" y="{117+i*30}" width="{max(3, 420*v/total):.0f}" height="10" fill="#b8955a">'
        f'<animate attributeName="width" from="0" to="{max(3, 420*v/total):.0f}" dur="1.6s"/></rect>'
        f'<text x="720" y="{128+i*30}" text-anchor="end">{100*v/total:.1f}%</text>'
        for i, (n, v) in enumerate(top))
    h = 130 + len(top) * 30
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {h}" width="760" height="{h}" '
            f'font-family="Georgia,serif" fill="#f1e3c2" font-size="16">'
            f'<rect width="760" height="{h}" rx="10" fill="#17120c"/>'
            f'<rect x="10" y="10" width="740" height="{h-20}" fill="none" stroke="#b8955a"/>'
            f'<text x="380" y="52" text-anchor="middle" font-size="22" letter-spacing="3">'
            f'{count} PUBLIC REPOS · {stars} STARS</text>'
            f'<text x="380" y="84" text-anchor="middle" font-style="italic" fill="#c9ab74">'
            f'Languages by code size</text>{rows}</svg>')

def main():
    found, sizes, count, stars = {}, {}, 0, 0
    for r in repos():
        count += 1
        stars += r["stargazers_count"]
        base = f"/repos/{USER}/{r['name']}"
        for lang, n in get(base + "/languages").items():
            sizes[lang] = sizes.get(lang, 0) + n
            if lang in LANGS: found[LANGS[lang][1]] = LANGS[lang]
            if lang == "Dockerfile": found["Docker"] = t(D, "Docker", "2496ED", "docker")
        if not r["size"]: continue
        tree = get(f"{base}/git/trees/{urllib.parse.quote(r['default_branch'])}?recursive=1")["tree"]
        files = [f for f in tree if f["type"] == "blob" and f["path"].split("/")[-1] in MANIFESTS
                 and "node_modules/" not in f["path"]]
        for f in files[:15]:
            blob = get(f"{base}/git/blobs/{f['sha']}")
            text = base64.b64decode(blob["content"]).decode("utf-8", "ignore")
            for d in dep_names(f["path"].split("/")[-1], text):
                if d in DEPS: found[DEPS[d][1]] = DEPS[d]

    blocks = []
    for cat in (L, F, B, M, D, A, W):
        items = [badge(*v) for v in found.values() if v[0] == cat]
        if items:
            blocks.append(f"<h4>{cat.replace('&', '&amp;')}</h4>\n<p>\n" + "\n".join(items) + "\n</p>")
    if not blocks:
        raise SystemExit("No technologies found; README left unchanged.")
    with open("README.md", encoding="utf-8") as fh: readme = fh.read()
    new, hits = re.subn(r"(<!--STACK:START-->).*?(<!--STACK:END-->)",
                        lambda m: m[1] + "\n" + "\n".join(blocks) + "\n" + m[2], readme, flags=re.S)
    if not hits: raise SystemExit("STACK markers missing from README.md")
    with open("README.md", "w", encoding="utf-8") as fh: fh.write(new)
    with open("assets/stats.svg", "w", encoding="utf-8") as fh: fh.write(stats_svg(count, stars, sizes))

if __name__ == "__main__":
    main()
