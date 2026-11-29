
import pandas as pd
import os
import json

def get_sku_expiry_loss(sku_code: str) -> str:
    """
    Tool for the AI to look up the exact total expiry loss for a specific SKU code.
    Use this whenever you need to know how much money was lost due to expiry for a product.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(current_dir))
    claims_file = os.path.join(project_root, 'data-pack', 'data', 'expiry_claims.csv')

    try:
        claims_df = pd.read_csv(claims_file)
        sku_claims = claims_df[(claims_df['sku_code'] == sku_code) & 
                               (claims_df['claim_type'].isin(['Expired', 'Near expiry']))]
        total_loss = sku_claims['claim_value_inr'].sum()

        if total_loss > 0:
            return f"The total expiry loss for SKU {sku_code} is ₹{total_loss:,.2f} INR."
        else:
            return f"Good news! No expiry loss found for SKU {sku_code}."
    except Exception as e:
        return f"Error reading data: {str(e)}"

def search_voice_notes(query: str = "") -> str:
    """
    Tool for the AI to read through transcribed voice notes from stockists and field agents.
    This provides qualitative context, complaints, or reasons behind expiries.
    """
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(current_dir))
        transcript_file = os.path.join(project_root, 'data-pack', 'data', 'transcripts.json')
        
        with open(transcript_file, 'r') as f:
            transcripts = json.load(f)
            
        if not transcripts:
            return "No voice notes found."
            
        result = "Voice Notes Transcripts:\n"
        for filename, text in transcripts.items():
            result += f"- {filename}: {text}\n"
            
        return result
    except Exception as e:
        return f"Error reading transcripts: {str(e)}"
