import folium
import requests
import time
import webbrowser

# ----------------------
# SELECT CITY
# ----------------------
CITY = "Vancouver"  # Change to: Toronto, Vancouver, Quebec

CITY_CONFIG = {
    "Toronto": {
        "center": [43.65107, -79.347015],
        "bbox": "43.58,-79.64,43.85,-79.11"
    },
    "Vancouver": {
        "center": [49.2827, -123.1207],
        "bbox": "49.20,-123.30,49.35,-123.00"
    },
    "Quebec": {
        "center": [46.8139, -71.2080],
        "bbox": "46.75,-71.40,46.90,-71.10"
    }
}

config = CITY_CONFIG[CITY]

# Create map
map_toronto = folium.Map(location=config["center"], zoom_start=12)

# Define chain keywords
CHAINS = {
    "Loblaws": ["loblaws"],
    "No Frills": ["no frills"],
    "Walmart": ["walmart"],
    "Metro": ["metro"],
    "Sobeys": ["sobeys"],
    "Costco": ["costco"],
    "FreshCo": ["freshco"],
}

# Create FeatureGroups
chain_groups = {chain: folium.FeatureGroup(name=chain, show=True) for chain in CHAINS}
other_group = folium.FeatureGroup(name="Other Stores", show=True)

# Overpass endpoints
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://z.overpass-api.de/api/interpreter"
]

# Query
query = f"""
[out:json][timeout:25];
(
  node["shop"="supermarket"]({config['bbox']});
  node["shop"="grocery"]({config['bbox']});
);
out body;
"""

# Fetch data
response_data = None
for url in OVERPASS_URLS:
    try:
        print(f"Trying: {url}")
        response = requests.get(
            url,
            params={'data': query},
            headers={'User-Agent': 'Mozilla/5.0'},
            timeout=30
        )
        response.raise_for_status()
        response_data = response.json()
        print("Success!")
        break
    except Exception as e:
        print(f"Failed: {e}")
        time.sleep(2)

if response_data is None:
    print("All Overpass endpoints failed.")
    exit()

# Detect chain
def detect_chain(name):
    name_lower = name.lower()
    for chain, keywords in CHAINS.items():
        for kw in keywords:
            if kw in name_lower:
                return chain
    return None

# Add markers
for element in response_data.get('elements', []):
    lat = element.get('lat')
    lon = element.get('lon')
    if lat is None or lon is None:
        continue

    name = element.get('tags', {}).get('name', 'Grocery Store')
    chain = detect_chain(name)

    group = chain_groups.get(chain, other_group)
    color = 'blue' if chain else 'red'

    folium.CircleMarker(
        location=[lat, lon],
        radius=5,
        color=color,
        fill=True,
        fill_color=color,
        fill_opacity=0.9,
        popup=name
    ).add_to(group)

    folium.Circle(
        location=[lat, lon],
        radius=1000,
        color=color,
        fill=True,
        fill_opacity=0.08
    ).add_to(group)

# Add layers
for group in chain_groups.values():
    group.add_to(map_toronto)
other_group.add_to(map_toronto)

folium.LayerControl(collapsed=False).add_to(map_toronto)

# Save and open
filename = f"{CITY.lower()}_grocery_map.html"
map_toronto.save(filename)

print(f"Map saved as {filename}")
webbrowser.open(filename)
