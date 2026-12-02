import json
import requests
requests.packages.urllib3.disable_warnings()

api_url = "https://10.0.99.4/restconf/data/ietf-interfaces:interfaces"
headers = {
    "Accept": "application/yang-data+json",
    "Content-type": "application/yang-data+json",
}
basicauth = ("ansible", "meow")
resp = requests.get(api_url, auth=basicauth, headers=headers, verify=False)
print(resp) # expect <Response [200]>
print(json.dumps(resp.json(), indent=2)) # the interfaces, as JSON
