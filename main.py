from fastapi import FastAPI, UploadFile, File, Form
import pandas as pd
from fastapi.responses import FileResponse
import os

app = FastAPI()

@app.post("/clean-csv/")
async def clean_csv(
    file: UploadFile = File(...),
    split_column: str = Form(None),      # column to split
    split_sep: str = Form(" "),          # separator
    combine_columns: str = Form(None),   # columns to combine, comma separated
    combine_sep: str = Form("-")         # separator for combining
):
    # Read uploaded CSV
    df = pd.read_csv(file.file)
    
    # -------------------------------
    # 1️⃣ Remove duplicates
    duplicates_count = df.duplicated().sum()
    df.drop_duplicates(inplace=True)
    
    # 2️⃣ Handle missing values
    numeric_cols = df.select_dtypes(include='number').columns
    df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].mean())
    
    non_numeric_cols = df.select_dtypes(exclude='number').columns
    df[non_numeric_cols] = df[non_numeric_cols].fillna('Unknown')
    
    # 3️⃣ Clean column names
    df.columns = df.columns.str.lower().str.strip().str.replace(' ','_').str.replace(r'[^\w_]', '', regex=True)
    
    # 4️⃣ Clean string columns
    string_cols = df.select_dtypes(include='object').columns
    for col in string_cols:
        df[col] = df[col].str.strip().str.lower()
    
    # 5️⃣ Remove invalid numeric values
    if 'age' in df.columns:
        df = df[df['age'] >= 0]
    if 'salary' in df.columns:
        df = df[df['salary'] >= 0]
    
    # 6️⃣ Split column (optional)
    if split_column and split_column in df.columns:
        new_cols = df[split_column].astype(str).str.split(split_sep, expand=True)
        for i, col in enumerate(new_cols.columns):
            df[f"{split_column}_part{i+1}"] = new_cols[col]
        df.drop(columns=[split_column], inplace=True)
    
    # 7️⃣ Combine columns (optional)
    if combine_columns:
        cols_to_combine = [col.strip() for col in combine_columns.split(",") if col.strip() in df.columns]
        if cols_to_combine:
            df["combined_column"] = df[cols_to_combine].astype(str).agg(combine_sep.join, axis=1)
    
    # -------------------------------
    # Save cleaned CSV
    cleaned_file = "cleaned_data.csv"
    df.to_csv(cleaned_file, index=False)
    
    # Return the cleaned CSV file directly
    return FileResponse(
        path=cleaned_file,
        media_type='text/csv',
        filename="cleaned_data.csv"
    )
