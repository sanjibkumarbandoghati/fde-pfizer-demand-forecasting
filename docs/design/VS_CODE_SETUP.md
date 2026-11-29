# 🚀 Local Execution Guide (VS Code)

## Prerequisites
1. Install Python (3.9 to 3.11 recommended).
2. Install Visual Studio Code (VS Code).

## Setup Instructions

1. **Open the Project:**
   - Extract the downloaded ZIP file.
   - Open VS Code.
   - Go to `File` -> `Open Folder...` and select the extracted `project_folder`.

2. **Open the Terminal:**
   - In VS Code, open a new terminal (`Terminal` -> `New Terminal`).

3. **Create a Virtual Environment (Highly Recommended):**
   - Run this command to create a virtual environment named `venv`:
     ```bash
     python -m venv venv
     ```
   - Activate it:
     - **Windows:** `venv\Scripts\activate`
     - **Mac/Linux:** `source venv/bin/activate`

4. **Install Dependencies:**
   - Install all required libraries by running:
     ```bash
     pip install -r requirements.txt
     ```

5. **Set up the AI API Key:**
   - Rename the file `.env.example` to `.env`.
   - Open the new `.env` file and replace `your_openai_api_key_here` with your actual OpenAI API key.

6. **Run the Application:**
   - Start the finished Streamlit server from the project root by running:
     ```bash
     streamlit run app.py
     ```
   - The application will automatically open in your default web browser!
