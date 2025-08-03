# FoxWQ Note Assistant

A Windows desktop application that automatically tracks FoxWQ Go games and lets you record move-by-move notes, then exports them to SGF, PGN, JSON, or text formats.

## Features

- **Automatic Game Detection**: Monitors FoxWQ windows and detects current move numbers
- **Move-by-Move Notes**: Record detailed notes for each move during gameplay
- **Export as JSON**

## Installation

### Option 1: Download Executable (Recommended)
1. Download the latest `Go_Notes_Helper.exe` from the [Releases](../../releases) page
2. Run the executable - no installation required!

### Option 2: Run from Source
1. Clone this repository
2. Install required dependencies:
   ```bash
   pip install psutil pywin32 tkinter
   ```
3. Run the application:
   ```bash
   python go_notes_helper.py
   ```

## Usage

1. **Launch the Application**: Run `Go_Notes_Helper.exe` or `python go_notes_helper.py`
2. **Start FoxWQ**: Open your FoxWQ Go game
3. **Begin Taking Notes**: The app automatically detects the current move number
4. **Record Notes**: Type your observations, analysis, or thoughts for each move
5. **Export Game**: When finished, reference the notes you've taken to review the game.

## Building from Source

To create your own executable:

```bash
# Using the build script (recommended)
python build.py

# Or manually with PyInstaller
pip install PyInstaller
pyinstaller --onefile --windowed --name "Go_Notes_Helper" go_notes_helper.py
```

## System Requirements

- Windows 10 or later
- FoxWQ Go application
- Python 3.8+ (only if running from source)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built for the FoxWQ Go gaming platform
- Uses Python's tkinter for the GUI
- Leverages Windows API for process monitoring
