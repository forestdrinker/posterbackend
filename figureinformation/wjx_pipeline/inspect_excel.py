
import pandas as pd
from pathlib import Path

# Path to the Excel file
excel_path = Path(r"d:\Fengniao\figureinformation\wjx_pipeline\data\00_downloads\348680042_按序号_数字人测试_1_1.xlsx")

try:
    df = pd.read_excel(excel_path)
    print("Columns found in Excel:")
    for col in df.columns:
        print(f" - {col}")
        
    print("\nFirst row sample:")
    print(df.iloc[0].to_dict())
    
except Exception as e:
    print(f"Error reading Excel: {e}")
