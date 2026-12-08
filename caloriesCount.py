import os
import re
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

# Configure OpenAI client to use OpenRouter
client = OpenAI(api_key=OPENROUTER_API_KEY, base_url=OPENROUTER_BASE_URL)

# ===============================
# Streamlit UI
# ===============================
st.set_page_config(page_title="Calories Estimator", layout="wide")
st.title("🍽️ Calories Estimator ")

st.write("""
Enter your foods or meals (one per line). The LLM will estimate calories for each item.
""")

meal_input = st.text_area(
    "Foods (one per line):",
    value="1 small plate chicken curry\n1 cup steamed rice\n1 apple"
)

# Optional: let user pick a model (must be provider-supported)
model_id = st.text_input(
    "Model ID (optional, leave blank for default free model):",
    value="meta-llama/llama-3.3-70b-instruct:free"
)

# ===============================
# Calculate Calories
# ===============================
if st.button("Estimate Calories"):
    if not OPENROUTER_API_KEY:
        st.error("⚠️ Please set your OPENROUTER_API_KEY environment variable.")
    elif not meal_input.strip():
        st.warning("Please enter at least one food item.")
    else:
        foods = [line.strip() for line in meal_input.split("\n") if line.strip()]
        results = {}
        total_calories = 0

        for food in foods:
            prompt = (
                f"Estimate the approximate calories in '{food}' in kcal. "
                "Respond with only the number."
            )

            try:
                # Call OpenRouter via OpenAI-compatible client
                response = client.chat.completions.create(
                    model=model_id,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0
                )

                # ⚡ Fix: access .content as attribute
                text = response.choices[0].message.content
                match = re.search(r"\d+", text)
                calories = int(match.group()) if match else 0

            except Exception as e:
                st.warning(f"Error for '{food}': {str(e)}")
                calories = 0

            results[food] = calories
            total_calories += calories

        # ===============================
        # Display results
        # ===============================
        st.subheader("Estimated Calories")
        for item, cal in results.items():
            st.write(f"**{item}** → {cal} kcal")

        st.markdown(f"### 🧮 Total Calories: {total_calories} kcal")


#python -m streamlit run caloriesCount.py