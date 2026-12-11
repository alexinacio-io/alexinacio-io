"""Generate public profile metrics from GitHub REST API, no private data."""
import json, os, urllib.request
from pathlib import Path
from datetime import datetime, timezone
from xml.sax.saxutils import escape

owner = os.environ['GITHUB_REPOSITORY_OWNER']
headers = {'Accept':'application/vnd.github+json','User-Agent':'netsys-glass-profile','X-GitHub-Api-Version':'2022-11-28'}
if os.getenv('GITHUB_TOKEN'):
    headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
def get(path):
    req = urllib.request.Request('https://api.github.com'+path, headers=headers)
    with urllib.request.urlopen(req,timeout=30) as response:
        return json.load(response)
profile = get('/users/'+owner)
stars = 0
page = 1
while True:
    repos = get(f'/users/{owner}/repos?type=owner&per_page=100&page={page}')
    stars += sum(r['stargazers_count'] for r in repos if not r.get('private') and not r.get('fork'))
    if len(repos)<100: break
    page += 1
metrics = [('PUBLIC REPOSITORIES', profile['public_repos']),('FOLLOWERS',profile['followers']),('STARS / OWNED NON-FORKS',stars)]
p = Path(__file__).resolve().parents[1]/'assets'/'metrics.svg'
svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="235" viewBox="0 0 1000 235"><defs><linearGradient id="b" x2="1" y2="1"><stop stop-color="#102746"/><stop offset=".55" stop-color="#080f1c"/><stop offset="1" stop-color="#3b1d24"/></linearGradient><linearGradient id="g" x2="1" y2="1"><stop stop-color="#e3edff" stop-opacity=".14"/><stop offset="1" stop-color="#e3edff" stop-opacity=".04"/></linearGradient></defs><rect width="1000" height="235" rx="25" fill="url(#b)"/><g font-family="Arial,Helvetica,sans-serif"><text x="26" y="35" fill="#ff956d" font-size="17" font-weight="bold" letter-spacing="2">04 / GITHUB ANALYTICS</text>'''
for i,(label,value) in enumerate(metrics):
    x=20+i*323
    svg+=f'<rect x="{x}" y="53" width="314" height="120" rx="18" fill="url(#g)" stroke="#a7bdd9" stroke-opacity=".3"/><text x="{x+20}" y="110" font-size="43" fill="#f4f7fd" font-weight="bold">{value:,}</text><text x="{x+20}" y="143" font-size="14" fill="#b4c6dd" font-weight="bold">{escape(label)}</text>'
svg+=f'<text x="26" y="207" font-size="15" fill="#b4c6dd">Public data only / @{escape(owner)} / Updated {datetime.now(timezone.utc):%Y-%m-%d} UTC</text></g></svg>'
p.write_text(svg,encoding='utf-8')
