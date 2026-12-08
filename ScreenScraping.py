import requests
from bs4 import BeautifulSoup
import csv

# URL for Visa daily chart page
url = "https://finviz.com/quote.ashx?t=V&p=d"

# Headers to mimic a real browser
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
}

# Fetch page
response = requests.get(url, headers=headers)
soup = BeautifulSoup(response.text, "html.parser")

# Find all tables (Finviz data is in a table with class 'snapshot-table2')
table = soup.find("table", class_="snapshot-table2")

data = {}

# Extract key/value pairs
for row in table.find_all("tr"):
    cells = row.find_all("td")
    for i in range(0, len(cells), 2):
        key = cells[i].text.strip()
        value = cells[i+1].text.strip()
        data[key] = value

# Write to CSV
with open("visa_stock_data.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["Metric", "Value"])
    for key, value in data.items():
        writer.writerow([key, value])

print("Data saved to visa_stock_data.csv")
