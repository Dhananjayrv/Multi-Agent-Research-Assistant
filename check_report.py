import requests

research_id = 'd4e99293-9269-4e11-ac0d-7c7d3508e2dd'

# Get report
r = requests.get(f'http://localhost:8000/api/v1/research/{research_id}/report')
print(f'Report: {r.status_code}')
if r.status_code == 200:
    data = r.json()
    print(f'Summary: {data["executive_summary"][:300]}...')
    print(f'Findings: {len(data["findings"])}')
    print(f'Sources: {len(data["sources"])}')
else:
    print(r.text)

# Get sources
r = requests.get(f'http://localhost:8000/api/v1/research/{research_id}/sources')
print(f'Sources: {r.status_code} - {len(r.json())} sources')

# Get evidence
r = requests.get(f'http://localhost:8000/api/v1/research/{research_id}/evidence')
print(f'Evidence: {r.status_code} - {len(r.json())} evidence')