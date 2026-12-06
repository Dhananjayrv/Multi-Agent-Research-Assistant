import requests
import json

research_id = '9b09995a-ff16-4dd0-a4ca-e27f96a26193'

# Get the report
url = f'http://localhost:8000/api/v1/research/{research_id}/report'
response = requests.get(url)
print(f'Report Status: {response.status_code}')
if response.status_code == 200:
    report = response.json()
    print(f'Executive Summary: {report["executive_summary"][:500]}...')
    print(f'Methodology: {report["methodology"][:300]}...')
    print(f'Findings count: {len(report["findings"])}')
    print(f'Sources count: {len(report["sources"])}')
    print(f'Conflicting findings: {len(report["conflicting_findings"])}')
    print(f'Limitations: {report["limitations"]}')
    print(f'Conclusions: {report["conclusions"]}')
    print(f'Recommendations: {report["recommendations"]}')
else:
    print(f'Error: {response.text}')