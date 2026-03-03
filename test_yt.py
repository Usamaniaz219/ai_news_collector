import requests
import re

url = "https://www.youtube.com/@AndrejKarpathy"
r = requests.get(url, timeout=10)
text = r.text

print("Length of response:", len(text))

# Different patterns
m1 = re.search(r'"channelId":"(UC[\w-]{22})"', text)
print("Pattern 1:", m1.group(1) if m1 else "Not Found")

m2 = re.search(r'itemprop="identifier" content="(UC[\w-]{22})"', text)
print("Pattern 2:", m2.group(1) if m2 else "Not Found")

m3 = re.search(r'rel="alternate" type="application/rss\+xml" title="RSS" href="https://www\.youtube\.com/feeds/videos\.xml\?channel_id=(UC[\w-]{22})"', text)
print("Pattern 3:", m3.group(1) if m3 else "Not Found")

m4 = re.search(r'canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', text)
print("Pattern 4:", m4.group(1) if m4 else "Not Found")
