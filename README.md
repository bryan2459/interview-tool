# Food Diary App 🍽

A Streamlit-based food diary application for tracking meals and calorie intake.

## Features
- 📋 Add, edit, and delete food entries
- 📅 Track meals by date and time
- 🔢 Monitor calorie intake
- 💾 Persistent SQLite database
- 🎨 Beautiful Streamlit UI

## Installation

1. Clone the repository:
```bash
git clone https://github.com/bryan2459/interview-tool.git
cd interview-tool
```

2. Install dependencies:
```bash
pip install -r requirements_clean.txt
```

## Running Locally

```bash
streamlit run fooddiary3.py
```

The app will open at `http://localhost:8501`

## Deployment

This app is deployed on Streamlit Cloud at: [Your Streamlit App URL]

## Requirements
- Python 3.8+
- Streamlit 1.52.2
- Pandas 2.3.3
- SQLite3 (built-in)

## Usage

1. **View Records**: See all food entries in the table
2. **Add New Entry**: Select "New" and fill in the form
3. **Edit Entry**: Select an existing entry and click "Update"
4. **Delete Entry**: Select an entry and click "Delete"

## Database

The app uses a SQLite database (`health.db`) to store food entries with the following fields:
- `id`: Unique identifier
- `entry_datetime`: Date and time of entry
- `meal`: Meal type (Breakfast, Lunch, Dinner, Snack)
- `food`: Food name/description
- `calories`: Calorie count

## Author
Created by bryan2459
