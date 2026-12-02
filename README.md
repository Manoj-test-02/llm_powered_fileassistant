# Resume File Assistant

A local Streamlit app that uses Cohere tool calling to browse and analyze resume
files. Ask questions in a chat interface, search for specific skills or
experience, and create text summaries without leaving the app.

## Features

- Reads text from PDF, TXT, and DOCX files.
- Lists and searches resumes in a folder you choose.
- Generates summaries and writes text files back into the selected folder.
- Restricts file access to the selected workspace.
- Keeps the Cohere API key in the current session instead of saving it to disk.

## Run locally

1. Create and activate a Python virtual environment.
2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Start the app:

   ```bash
   streamlit run app.py
   ```

4. In the sidebar, enter your Cohere API key and select the folder containing
   the resumes.

## Example prompts

- "Summarize every resume in the selected folder."
- "Find resumes mentioning Python experience."
- "Create a summary file named summary.txt for resume_john_doe.pdf."
- "Compare the top candidates and highlight their relevant skills."

## Limitations

Scanned PDF pages may not contain extractable text. OCR is not included, so
image-only PDFs will need to be converted to searchable PDFs before use.

## Project structure

```text
llm_powered_fileassistant/
├── app.py                  # Streamlit chat interface
├── fs_tools.py             # Resume file listing, reading, searching, and writing
├── llm_file_assistant.py   # Cohere chat and tool-calling logic
├── requirements.txt        # Python dependencies
├── resumes/                # Default folder for resume files
├── tests/                  # Application tests
└── README.md               # Project documentation
```
