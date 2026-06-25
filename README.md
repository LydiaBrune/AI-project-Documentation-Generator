# AI Project Documentation Generator

AI Project Documentation Generator is a production-ready Streamlit application that creates professional software project documentation using the Google Gemini API. Users can enter project details manually, upload existing `.txt` or `.md` notes, generate multiple documentation sections, edit the output, and export separate section files as Markdown, PDF, and DOCX.

## Features

- Modern Streamlit interface with sidebar controls and status messages
- Gemini-powered generation for README, user guide, test cases, deployment guide, and architecture overview
- Upload support for `.txt` and `.md` files to enrich generation context
- Editable generated sections displayed in separate tabs
- Per-section Markdown, PDF, and DOCX download controls
- Complete PDF export using ReportLab
- Complete DOCX export using `python-docx`
- Automatic section and complete file saving under `generated_docs/`
- Environment-based API key loading with `python-dotenv`
- Modular Python architecture with reusable prompt, client, file, and PDF helpers
- Retry logic and user-friendly API error handling

## Project Structure

```text
project/
+-- app.py
+-- prompts.py
+-- gemini_client.py
+-- file_utils.py
+-- pdf_generator.py
+-- docx_generator.py
+-- requirements.txt
+-- .env
+-- generated_docs/
+-- README.md
```

## Installation

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Configuration

Create a Gemini API key in Google AI Studio:

1. Open [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Sign in with your Google account.
3. Create an API key.
4. Add the key to `.env`:

```env
GEMINI_API_KEY=your_real_api_key
```

The application loads this value securely at runtime with `python-dotenv`.

## Running the Application

Start the Streamlit app:

```bash
streamlit run app.py
```

Open the local URL shown in your terminal, usually:

```text
http://localhost:8501
```

## Usage

1. Enter the project name, description, features, and technology stack.
2. Optionally upload a `.txt` or `.md` file containing project notes.
3. Select a Gemini model in the sidebar if needed.
4. Click **Generate Documentation**.
5. Review and edit each generated section in its tab.
6. Download individual Markdown, PDF, or DOCX section files.
7. Export the complete documentation package as PDF or DOCX.
8. Use **Save Edited Files** to persist revised Markdown, PDF, and DOCX files in `generated_docs/`.

## Screenshots

Add screenshots of the running application here after launch:

- Main project details form
- Generated documentation tabs
- PDF and DOCX export workflow

## Future Improvements

- Add organization-specific documentation templates
- Support export to DOCX
- Add structured JSON project intake
- Provide model temperature and length controls
- Add authentication for team deployments
- Store generation history in a database

## Notes

Generated documentation quality depends on the detail and accuracy of the project information supplied by the user. Review generated output before sharing or deploying it as official project documentation.
