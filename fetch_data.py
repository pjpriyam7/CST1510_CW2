from pathlib import Path
import pandas as pd
import requests


# GitHub API settings
URL = "https://api.github.com/orgs/python/repos"
PARAMS = {"per_page": 100}
# Data processing settings
RECORDS_KEY = None
RENAME = {}
KEEP = [
    "name",
    "language",
    "stargazers_count",
    "forks_count",
    "open_issues_count",
    "size",
    "created_at"
]

MUST_HAVE = ["language"]
# Output file location
RAW_FILE = Path(__file__).parent / "DATA" / "raw.csv"


def get_data(url, params):
    """Fetch JSON data from an API."""
    try:
        response = requests.get(url, params=params, timeout=15)    #Sending a GET request to the API
        response.raise_for_status()                                #Check whether request was successful
        return response.json()                                    #Convert JSON response into python data

    except requests.RequestException as error:
        print("API request failed:", error)   #Handle API connection and request errors
        return None


def make_table(data, records_key):
    """Convert API records into a pandas DataFrame."""
    #Extract records if they are stored under a dictionary key
    records = data[records_key] if records_key else data
    #Convert JSON records into a table
    return pd.json_normalize(records, sep="_")


def tidy_data(df):
    """Clean the DataFrame and keep the required columns."""
    tidy = df.rename(columns=RENAME) #Renaming columns where needed
    tidy = tidy[KEEP] #Keeping only selected columns
    tidy = tidy.dropna(subset=MUST_HAVE)  # Removing records with missing required values
    return tidy


def save_data(df, path):
    """Save the cleaned DataFrame as a CSV file."""
    path.parent.mkdir(parents=True, exist_ok=True) #Create the parent folder if does not exist
    df.to_csv(path, index=False)                   #saving dataFrame without index column
    print("Saved", len(df), "rows to", path)       #Display the number of saved records


if __name__ == "__main__":

    data = get_data(URL, PARAMS)  #Fetching repository data from Github

    if data is not None:
        #Convert JSON data into a DataFrame
        table = make_table(data, RECORDS_KEY)
        #Clean the repository data
        tidy = tidy_data(table)
        # Display preview of the cleaned data
        print(tidy.head())
        #Save the cleaned data as a CSV file
        save_data(tidy, RAW_FILE)
