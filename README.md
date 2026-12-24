# Script Reader

Script Reader is a Python desktop teleprompter for Windows. Paste your script or open a file, press **Start**, and read aloud. The app highlights the next word and crosses out words as it recognizes them. It advances one reading line at a time.

## Run on Windows

Install 64-bit Python with Tkinter, then double-click **Start Script Reader.cmd**. The launcher installs packages into a virtual environment in this folder on the first run. In PowerShell, you can also run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

The first time you press **Start**, the app downloads the [40 MB English speech model](https://alphacephei.com/vosk/models). Wait for **Listening** before reading. If the download is unavailable, you can download and extract the model manually so its `am` folder is at `models/vosk-model-small-en-us-0.15/am`. Subsequent sessions work offline. The app processes microphone audio locally in memory.

## Read a script

- Paste text into the editor, or open a `.txt`, `.md`, `.docx`, `.pptx`, or text-based `.pdf` file. For PowerPoint, the app uses each slide's speaker notes when available and the visible slide text otherwise. You can edit the imported text before reading.
- Press **Stop** to pause, then **Resume** to continue from the same spot. While paused, **Skip word** moves past a missed word and **Restart** clears reading progress. Edit the script to start a fresh reading session.
- The built-in model recognizes English. For harder-to-recognize items such as numbers and abbreviations, write the words as you plan to say them.

## File import details

- TXT and Markdown accept UTF-8, Windows-1252, and UTF-16 or UTF-32 with a byte-order mark. Markdown stays editable as source text.
- Word includes paragraphs and nested tables. Merged cells are read once.
- PowerPoint uses speaker notes when present and falls back to slide text, including groups and tables.
- PDF import uses selectable text. For scanned or password-protected files, paste from a text copy or open an unlocked copy.
- Use **Ctrl+Z** in the editor to undo an import and recover the previous script.

Run the test suite in PowerShell after installing the dependencies:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Microphone access

Use **Mic settings** to open Windows Settings. Turn on **Microphone access** and **Let desktop apps access your microphone**. Windows keeps these settings for future sessions. The app uses the default microphone selected under **Settings > System > Sound > Input**. [Windows microphone permissions](https://support.microsoft.com/en-us/windows/privacy/turn-on-app-permissions-for-your-microphone-in-windows)

The app uses Windows WASAPI shared mode, so it can listen while other apps also use the microphone in shared mode. Listening continues while you switch to another app. Press **Stop** or close Script Reader to release its microphone stream. [Windows shared and exclusive audio streams](https://learn.microsoft.com/en-us/windows/win32/coreaudio/exclusive-mode-streams)
