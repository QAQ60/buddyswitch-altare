import os, json, urllib.request

TOKEN = os.environ["GITHUB_TOKEN"]

def gql(query):
    body = json.dumps({"query": query}).encode()
    r = urllib.request.Request("https://api.github.com/graphql", data=body, method="POST")
    r.add_header("Authorization", "Bearer " + TOKEN)
    r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=30) as resp:
        return json.loads(resp.read())

q = '''{ user(login:"QAQ60") {
  packages(first:50) { nodes { id name packageType } }
} }'''
d = gql(q)
if "errors" in d:
    print("errors:", json.dumps(d["errors"], ensure_ascii=False)[:400])
pkgs = d.get("data", {}).get("user", {}).get("packages", {}).get("nodes", [])
print("count:", len(pkgs))
for p in pkgs:
    print("  ", p.get("name"), p.get("packageType"), p.get("id"))
    if p.get("name") == "buddyswitch-altare":
        mv = gql('mutation { updatePackageVisibility(input:{id:"%s", visibility:PUBLIC}) { package { name } } }' % p["id"])
        print("  >>> result:", json.dumps(mv, ensure_ascii=False)[:300])
