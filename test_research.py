import requests
import time

url = 'http://localhost:8000/api/v1/research'
payload = {
    'question': 'test research about AI agents',
    'depth': 'quick'
}
response = requests.post(url, json=payload)
print(f'Create Status: {response.status_code}')
data = response.json()
print(f'Response: {response.text}')

research_id = data['research_id']

time.sleep(3)

status_resp = requests.get(f'http://localhost:8000/api/v1/research/{data["research_id"]}')
print(f'Status: {status_resp.status_code}')
print(f'Response: {status_resp.text}')