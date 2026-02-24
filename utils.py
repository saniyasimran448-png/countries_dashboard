import requests

def fetch_all_countries():
    """
    Fetch all countries from REST Countries API
    with flags as image URLs.
    """
    url = "https://restcountries.com/v3.1/all?fields=name,capital,region,population,area,flags"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        print(f"Fetched {len(data)} countries from API")
        return data
    except requests.RequestException as e:
        print(f"Error fetching countries: {e}")
        return []