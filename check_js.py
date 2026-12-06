import requests
import re

r = requests.get('http://localhost:3000/assets/index-BcLQ2TB7.js')

# Search for API URL in the bundle
matches = re.findall(r'https?://[^\s"\'<>]+', r.text)
for m in matches[:20]:
    print(m)
print('---')
matches = re.findall(r'api/v1[^\s"\'<>]*', r.text)
for m in matches[:20]:
    print(m)
print('---')
# Search for localhost
matches = re.findall(r'localhost[^\s"\'<>]*', r.text)
for m in matches[:20]:
    print(m)