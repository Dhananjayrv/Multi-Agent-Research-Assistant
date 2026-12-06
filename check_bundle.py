import requests
import re

r = requests.get('http://localhost:3000/assets/index-BcLQ2TB7.js')

# Search for console.error patterns
matches = re.findall(r'console\.error\([^)]*\)', r.text)
for m in matches[:10]:
    print(m)
print('---')

# Search for error strings
matches = re.findall(r'"[^"]*[Ee]rror[^"]*"', r.text)
for m in matches[:20]:
    print(m)