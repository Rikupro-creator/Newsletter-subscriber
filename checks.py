import requests
import pandas as pd
from tqdm import tqdm

# Load dataset
data = pd.read_csv("C:/Users/USER/Downloads/9 List.csv")

def check_links_and_update(df, url_column, timeout=5):
    status_list = []  # Store results for the new column

    for url in tqdm(df[url_column], desc="Checking URLs"):
        try:
            response = requests.get(url, timeout=timeout)

            if response.status_code == 200 or response.status_code==429:
                status_list.append("Success")
                print(f"[OK] {url} → {response.status_code}")
            else:
                status_list.append("Fail")
                print(f"[FAIL] {url} → {response.status_code}")

        except Exception as e:
            status_list.append("Error")
            print(f"[ERROR] {url} → {e}")

    # Add the new column to the dataset
    df["status"] = status_list

    return df


# -------------------------
# Run the function
# -------------------------
updated_data = check_links_and_update(data, "store_url")

# Save recreated dataset
output_path = "C:/Users/USER/Downloads/9 List_checked.csv"
updated_data.to_csv(output_path, index=False)

print("\nDataset saved to:", output_path)
print(updated_data.head())
