import os
import requests

diff = open("diff.txt").read()
if not diff.strip():
    print("No changes to review.")
    raise SystemExit(0)

model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
url = ("https://generativelanguage.googleapis.com/v1beta/models/"
       + model + ":generateContent?key=" + os.environ["GEMINI_API_KEY"])

prompt = (
    "Act as a senior DevOps engineer and review the pull request. "
    "Look at this code diff and list, in simple words: bugs, security "
    "problems, and improvements. Keep it short and use bullet points.\n\n"
    + diff
)

try:
    r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=60)
    data = r.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
except Exception as e:
    text = f"AI review could not run: {e}"

print("## AI Code Review\n\n" + text)
