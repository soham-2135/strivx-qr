import getpass
from pathlib import Path

p = Path(".env")
key = getpass.getpass("Groq API key: ").strip()
assert key.startswith("gsk_") and len(key) > 30
lines = p.read_text().splitlines()
changes = {"GROQ_API_KEY": key, "AI_PROVIDER": "groq"}
seen = set()
out = []
for line in lines:
    name = line.split("=", 1)[0]
    if name in changes:
        out.append(name + "=" + changes[name])
        seen.add(name)
    else:
        out.append(line)
out.extend(name + "=" + value for name, value in changes.items() if name not in seen)
p.write_text("\n".join(out) + "\n")
print("Saved Groq configuration in ignored local .env; key omitted.")
