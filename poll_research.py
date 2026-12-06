import requests
import json
import time

research_id = '9b09995a-ff16-4dd0-a4ca-e27f96a26193'
url = f'http://localhost:8000/api/v1/research/{research_id}'

for i in range(60):
    response = requests.get(url)
    data = response.json()
    status = data['status']
    progress = data['progress'] * 100
    step = data['current_step'] or '-'
    print(f'[{i*3}s] Status: {status} | Progress: {progress:.0f}% | Step: {step}')
    if status in ['completed', 'failed']:
        if data['error']:
            print(f'Error: {data["error"]}')
        break
    time.sleep(3)