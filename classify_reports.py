import os
import ollama
import pandas as pd
from typing import Optional, Dict

# --- CONFIGURATION ---
# Define the directory where your reports are stored
REPORT_FOLDER = "reports" 
# Define the LLM model you want to use (ensure this model is pulled via 'ollama pull')
LLM_MODEL = "gemma4" 
# Define the possible classifications the LLM should return
VALID_CLASSIFICATIONS = ["BUG", "QUESTION", "PETITION"]

def classify_report(report_content: str) -> Optional[str]:
    """
    Calls the local Ollama LLM to classify the provided report content.

    Args:
        report_content: The full text of the report file.

    Returns:
        The classified label (e.g., "BUG", "QUESTION", "PETITION"), 
        or None if classification fails.
    """
    print("  -> Sending report to LLM for classification...")
    
    # Structured Prompt Engineering: This forces the LLM to act as a strict classifier
    prompt = f"""
    You are a highly professional classification engine. Your only task is to analyze the following report text and assign it exactly one label from this predefined list: {', '.join(VALID_CLASSIFICATIONS)}.

    The labels mean:
    - BUG: A functional error, something is broken, or unexpected behavior.
    - QUESTION: A request for clarification, how-to guidance, or informational query.
    - PETITION: A request for a new feature, expansion, or product improvement.

    Do not provide any explanation or preamble. Respond ONLY with the single label (e.g., BUG, QUESTION, PETITION).

    --- REPORT START ---
    {report_content}
    --- REPORT END ---
    """
    
    try:
        # Calling the local LLM via Ollama
        response = ollama.chat(
            model=LLM_MODEL, 
            messages=[{"role": "user", "content": prompt}],
            options={'temperature': 0.1} # Low temperature for deterministic classification
        )
        
        # Clean up the response text to ensure it matches a valid classification
        raw_classification = response['message']['content'].strip().upper()
        
        # Validation check
        if raw_classification in VALID_CLASSIFICATIONS:
            return raw_classification
        else:
            print(f"  [WARN] LLM returned an invalid or ambiguous response: '{raw_classification}'")
            return None

    except ollama.ResponseError as e:
        print(f"\n🚨 ERROR: Ollama ResponseError. Ensure Ollama is running and '{LLM_MODEL}' is pulled.")
        print(f"Details: {e}")
        return None
    except Exception as e:
        print(f"\n🚨 FATAL ERROR during LLM call: {e}")
        return None


def process_reports(folder_path: str) -> pd.DataFrame:
    """
    Iterates through all .txt files in the folder, classifies them, and collects data.

    Args:
        folder_path: The directory containing the reports.

    Returns:
        A DataFrame containing the metadata and classification results.
    """
    if not os.path.exists(folder_path):
        print(f"\n🛑 Error: Report folder '{folder_path}' not found. Please create it and add reports.")
        return pd.DataFrame()

    report_data = []
    file_names = [f for f in os.listdir(folder_path) if f.endswith(".txt")]

    if not file_names:
        print(f"\n⚠️ No .txt reports found in the folder '{folder_path}'.")
        return pd.DataFrame()

    print(f"\n--- Starting Classification Process for {len(file_names)} Reports ---")

    for filename in file_names:
        filepath = os.path.join(folder_path, filename)
        print(f"\nProcessing file: {filename}")
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
        except IOError as e:
            print(f"  [ERROR] Could not read file {filename}: {e}")
            content = None
        
        classification = None
        if content:
            classification = classify_report(content)
            print(f"  ✅ Classification Complete. Result: {classification if classification else 'FAILURE'}")

        # Store results
        report_data.append({
            'filename': filename,
            'classification': classification,
            'status': 'SUCCESS' if classification else 'FAILED'
        })

    return pd.DataFrame(report_data)


def save_summary(dataframe: pd.DataFrame, folder_path: str):
    """
    Saves the classification summary to a CSV file in the report folder.
    """
    if dataframe.empty:
        print("\n❌ Cannot save summary. No data was processed.")
        return

    output_filename = "classification_summary.csv"
    output_filepath = os.path.join(folder_path, output_filename)
    
    try:
        dataframe.to_csv(output_filepath, index=False)
        print("\n" + "="*50)
        print(f"✅ SUCCESS! Summary saved to: {output_filepath}")
        print("="*50)
    except Exception as e:
        print(f"\n🛑 Error saving CSV file: {e}")


if __name__ == "__main__":
    # Ensure the folder exists for the program to run without immediate failure
    os.makedirs(REPORT_FOLDER, exist_ok=True)

    # 1. Process the reports
    results_df = process_reports(REPORT_FOLDER)
    
    # 2. Save the summary
    save_summary(results_df, REPORT_FOLDER)