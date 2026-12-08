import requests
from bs4 import BeautifulSoup
import re

def get_roe_roa_roic(ticker: str):
    url = f"https://finviz.com/quote.ashx?t={ticker}&p=d"
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(url, headers=headers)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    text = soup.get_text(separator=" ")

    patterns = {
        "ROA": r"ROA\s+([\d\.]+%)",
        "ROE": r"ROE\s+([\d\.]+%)",
        "ROIC": r"ROIC\s+([\d\.]+%)"
    }

    metrics = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, text)
        metrics[key] = match.group(1) if match else None

    return metrics

# Example usage
data = get_roe_roa_roic("V")
print(data)
