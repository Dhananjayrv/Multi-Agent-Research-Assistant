import requests
import json

research_id = '9b09995a-ff16-4dd0-a4ca-e27f96a26193'

# Get sources
url = f'http://localhost:8000/api/v1/research/{research_id}/sources'
response = requests.get(url)
print(f'Sources Status: {response.status_code}')
if response.status_code == 200:
    sources = response.json()
    print(f'Sources count: {len(sources)}')
    for s in sources[:3]:
        print(f'  - {s["title"]} ({s["source_type"]})')

# Get evidence
url = f'http://localhost:8000/api/v1/research/{research_id}/evidence'
response = requests.get(url)
print(f'Evidence Status: {response.status_code}')
if response.status_code == 200:
    evidence = response.json()
    print(f'Evidence count: {len(evidence)}')
    for e in evidence[:3]:
        print(f'  - {e["claim"][:100]}...')