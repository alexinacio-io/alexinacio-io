"""Render public/profile-visible aggregate GitHub analytics. No private repository names or code."""
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
QUERY = '''query($from:DateTime!, $to:DateTime!) {
  viewer { login createdAt contributionsCollection(from:$from,to:$to) {
    totalCommitContributions
    contributionCalendar { totalContributions weeks { contributionDays { date contributionCount weekday } } }
  } }
}'''
COLORS = ['#19283c','#58362f','#96442e','#d25a37','#ff956d']

def fetch(owner, token):
    if not token.strip():
        raise RuntimeError('Configure the PROFILE_METRICS_TOKEN repository secret. Existing assets retained.')
    headers = {'Accept':'application/vnd.github+json','User-Agent':'netsys-glass-profile','Authorization':'Bearer '+token}
    def request(path, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        req = Request('https://api.github.com'+path,data=data,headers={**headers,'Content-Type':'application/json'})
        with urlopen(req,timeout=40) as res:
            return json.load(res)
    now = datetime.now(timezone.utc)
    start = datetime.combine(now.date()-timedelta(days=364),datetime.min.time(),tzinfo=timezone.utc)
    response = request('/graphql',{'query':QUERY,'variables':{'from':start.isoformat(),'to':now.isoformat()}})
    if response.get('errors') or not (response.get('data') or {}).get('viewer'):
        raise RuntimeError('Contribution calendar unavailable; existing assets retained. Check Actions token/API permissions.')
    user=response['data']['viewer']
    if user['login'].casefold() != owner.casefold():
        raise RuntimeError('PROFILE_METRICS_TOKEN must belong to the profile owner. Existing assets retained.')
    collection=user['contributionsCollection']
    cal=collection['contributionCalendar']
    days=[d for w in cal['weeks'] for d in w['contributionDays']]
    active=sum(d['contributionCount']>0 for d in days)
    if cal['totalContributions'] <= 0 or active == 0:
        raise RuntimeError('Unexpected empty contribution calendar; existing assets retained. Check token scope and account visibility.')
    return {'owner':owner,'calendar':cal,'year':user['createdAt'][:4],
            'active':active,'commits':collection['totalCommitContributions'],
            'updated':now.date().isoformat()}

def render(data=None, motion=True):
    # A pending state is intentionally not populated with sample contribution counts.
    parts=['''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="545" viewBox="0 0 1000 545" role="img">
<defs>
<linearGradient id="bg" x2="1" y2="1"><stop stop-color="#102746"/><stop offset=".55" stop-color="#080f1c"/><stop offset="1" stop-color="#1a1721"/></linearGradient>
<radialGradient id="blue"><stop stop-color="#387bd4" stop-opacity=".53"/><stop offset="1" stop-color="#387bd4" stop-opacity="0"/></radialGradient>
<radialGradient id="orange"><stop stop-color="#ff512b" stop-opacity=".52"/><stop offset="1" stop-color="#ff512b" stop-opacity="0"/></radialGradient>
<linearGradient id="glass" x2=".9" y2="1"><stop stop-color="#e3edff" stop-opacity=".14"/><stop offset=".48" stop-color="#c5d7f4" stop-opacity=".035"/><stop offset="1" stop-color="#e3edff" stop-opacity=".09"/></linearGradient>
<linearGradient id="edge" x2="1" y2="1"><stop stop-color="#dbe8ff" stop-opacity=".48"/><stop offset=".55" stop-color="#a7bdd9" stop-opacity=".14"/><stop offset="1" stop-color="#ff956d" stop-opacity=".4"/></linearGradient>
<linearGradient id="wave"><stop stop-color="#ff956d" stop-opacity="0"/><stop offset=".65" stop-color="#ff956d" stop-opacity=".11"/><stop offset="1" stop-color="#ff956d" stop-opacity="0"/></linearGradient>
<pattern id="grid" width="36" height="36" patternUnits="userSpaceOnUse"><path d="M36 0H0V36" stroke="#b4c8e6" stroke-opacity=".065" fill="none"/></pattern>
<clipPath id="heat-clip"><rect x="43" y="328" width="914" height="116" rx="4"/></clipPath>
</defs><rect width="1000" height="545" rx="25" fill="url(#bg)"/><rect width="1000" height="545" rx="25" fill="url(#grid)"/>
<ellipse cx="80" cy="196" rx="430" ry="392" fill="url(#blue)"/><ellipse cx="920" cy="87" rx="340" ry="413" fill="url(#orange)"/>
<g font-family="Arial, Helvetica, sans-serif">''']
    def text(x,y,s,size=17,color='#b4c6dd',weight=400,extra=''):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" {extra}>{escape(str(s))}</text>')
    def card(x,y,w,h):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="url(#glass)" stroke="url(#edge)" stroke-width="1.2"/>')
    text(26,35,'04  /  ENGINEERING ANALYTICS',17,'#ff956d',600,'letter-spacing="2"')
    total=data['calendar']['totalContributions'] if data else None
    def fmt(v): return f'{v:,}' if isinstance(v,int) else (v if v else '—')
    entries=[('CONTRIBUTIONS', total, 'Last 365 days / API visible'),
             ('GITHUB JOURNEY', data['year'] if data else None, 'Member since'),
             ('ACTIVE DAYS', data['active'] if data else None, 'Days with contributions'),
             ('COMMIT CONTRIBUTIONS', data['commits'] if data else None, 'API-visible commits / 365 days')]
    for i,(label,value,detail) in enumerate(entries):
        x=20+(i%2)*485; y=53+(i//2)*110
        card(x,y,475,100)
        text(x+16,y+22,label,15,'#ffab8d',700,'letter-spacing="1"')
        text(x+16,y+62,fmt(value),39,'#f4f7fd',700)
        text(x+17,y+86,detail,15,'#b4c6dd')
    card(20,275,960,214); text(43,302,'CONTRIBUTION ENERGY FLOW',15,'#ff956d',700,'letter-spacing="1.3"')
    if data:
        weeks=data['calendar']['weeks']; step=min(17.2,914/max(len(weeks),1)); cell=step-3; last_month=None
        peak=max((d['contributionCount'] for week in weeks for d in week['contributionDays']),default=0)
        for i,week in enumerate(weeks):
            for day in week['contributionDays']:
                dt=date.fromisoformat(day['date']); count=day['contributionCount']; x=43+i*step; y=328+day['weekday']*16.5
                if dt.month!=last_month:
                    if i==0 or dt.day<=7: text(x,321,dt.strftime('%b'),11)
                    last_month=dt.month
                level=0 if count==0 else min(4,1+int(3*count/max(peak,1)))
                parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell:.2f}" height="13.5" rx="3" fill="{COLORS[level]}"/>')
        if motion:
            parts.append('<g clip-path="url(#heat-clip)"><rect x="-210" y="328" width="210" height="116" fill="url(#wave)"><animate attributeName="x" from="-210" to="1000" dur="8s" repeatCount="indefinite"/></rect></g>')
        text(43,469,'Daily activity / API-visible contributions',14)
        text(826,469,'Less',12)
        for i,c in enumerate(COLORS): parts.append(f'<rect x="{860+i*15}" y="458" width="11" height="11" rx="2" fill="{c}"/>')
        text(941,469,'More',12)
        text(26,520,f"@{data['owner']} / Updated {data['updated']} UTC / Aggregate counts only",15)
    else:
        text(500,380,'Awaiting first GitHub Actions update',24,'#f4f7fd',700,'text-anchor="middle"')
        text(500,410,'No sample or estimated activity is published.',17,extra='text-anchor="middle"')
        text(26,520,'@alexinacio-io / Live data pending',15)
    parts.append('</g></svg>')
    return '\n'.join(parts)

def main():
    data=fetch(os.environ['GITHUB_REPOSITORY_OWNER'],os.environ.get('PROFILE_METRICS_TOKEN', ''))
    for motion, dest in [(True,ROOT/'assets/metrics.svg'),(False,ROOT/'assets/static/metrics.svg')]:
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(render(data,motion),encoding='utf-8')

if __name__=='__main__': main()
