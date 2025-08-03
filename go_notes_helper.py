#!/usr/bin/env python3
"""
Go Notes Helper for FoxWQ
A simple application to record notes during Go games with automatic move number detection.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import win32gui
import win32process
import psutil
import re
import json
import os
from datetime import datetime
import threading
import time

class GoNotesHelper:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Go Notes Helper")
        self.root.geometry("600x500")
        
        # Game state
        self.current_move = 0
        self.game_notes = {}
        self.game_info = {
            'start_time': None,
            'players': {'black': '', 'white': ''},
            'game_title': ''
        }
        
        # Monitoring
        self.monitoring = False
        self.monitor_thread = None
        
        self.setup_ui()
        self.start_monitoring()
        
    def setup_ui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Game status section
        status_frame = ttk.LabelFrame(main_frame, text="Game Status", padding="5")
        status_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        status_frame.columnconfigure(1, weight=1)
        
        ttk.Label(status_frame, text="Current Move:").grid(row=0, column=0, sticky=tk.W)
        self.move_label = ttk.Label(status_frame, text="Not detected", font=("Arial", 12, "bold"))
        self.move_label.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        ttk.Label(status_frame, text="Game:").grid(row=1, column=0, sticky=tk.W)
        self.game_label = ttk.Label(status_frame, text="No game detected")
        self.game_label.grid(row=1, column=1, sticky=tk.W, padx=(10, 0))
        
        # Note input section
        input_frame = ttk.LabelFrame(main_frame, text="Add Note", padding="5")
        input_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        input_frame.columnconfigure(0, weight=1)
        
        self.note_text = tk.Text(input_frame, height=4, width=50)
        self.note_text.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        button_frame = ttk.Frame(input_frame)
        button_frame.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        ttk.Button(button_frame, text="Save Note", command=self.save_note).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="Clear", command=self.clear_note).pack(side=tk.LEFT, padx=(5, 0))
        
        # Notes display section
        notes_frame = ttk.LabelFrame(main_frame, text="Game Notes", padding="5")
        notes_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        notes_frame.columnconfigure(0, weight=1)
        notes_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Treeview for notes
        self.notes_tree = ttk.Treeview(notes_frame, columns=('Move', 'Note'), show='headings', height=10)
        self.notes_tree.heading('Move', text='Move')
        self.notes_tree.heading('Note', text='Note')
        self.notes_tree.column('Move', width=80)
        self.notes_tree.column('Note', width=400)
        
        # Scrollbar for treeview
        scrollbar = ttk.Scrollbar(notes_frame, orient=tk.VERTICAL, command=self.notes_tree.yview)
        self.notes_tree.configure(yscrollcommand=scrollbar.set)
        
        self.notes_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Control buttons
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        ttk.Button(control_frame, text="New Game", command=self.new_game).pack(side=tk.LEFT)
        ttk.Button(control_frame, text="Save Notes", command=self.save_notes_to_file).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Button(control_frame, text="Load Notes", command=self.load_notes_from_file).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Button(control_frame, text="Export", command=self.export_notes).pack(side=tk.LEFT, padx=(5, 0))
        
        # Bind Enter to save note, Shift+Enter for new line
        self.note_text.bind('<Return>', self.handle_enter_key)
        self.note_text.bind('<Control-Return>', lambda e: self.save_note())  # Keep Ctrl+Enter as backup
        
    def find_foxwq_window(self):
        """Find FoxWQ window and extract move information from title."""
        def enum_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if 'foxwq' in title.lower() or 'move' in title.lower():
                    windows.append((hwnd, title))
            return True
        
        windows = []
        win32gui.EnumWindows(enum_windows_callback, windows)
        
        for hwnd, title in windows:
            # Look for move number in title
            move_match = re.search(r'\[move (\d+)\]', title, re.IGNORECASE)
            if move_match:
                return int(move_match.group(1)), title
                
        return None, None
    
    def monitor_foxwq(self):
        """Monitor FoxWQ window for move changes."""
        while self.monitoring:
            try:
                move_num, game_title = self.find_foxwq_window()
                
                if move_num is not None:
                    if move_num != self.current_move:
                        self.current_move = move_num
                        # Update UI in main thread
                        self.root.after(0, self.update_move_display)
                    
                    if game_title and game_title != self.game_info.get('game_title', ''):
                        self.game_info['game_title'] = game_title
                        if self.game_info.get('start_time') is None:
                            self.game_info['start_time'] = datetime.now()
                        self.root.after(0, self.update_game_display)
                else:
                    # No game detected
                    self.root.after(0, lambda: self.move_label.config(text="Not detected"))
                    self.root.after(0, lambda: self.game_label.config(text="No game detected"))
                    
            except Exception as e:
                print(f"Monitoring error: {e}")
            
            time.sleep(1)  # Check every second
    
    def update_move_display(self):
        """Update the move display in the UI."""
        self.move_label.config(text=f"Move {self.current_move}")
        
    def update_game_display(self):
        """Update the game display in the UI."""
        self.game_label.config(text=self.game_info['game_title'][:80] + "..." if len(self.game_info['game_title']) > 80 else self.game_info['game_title'])
    
    def start_monitoring(self):
        """Start monitoring FoxWQ."""
        if not self.monitoring:
            self.monitoring = True
            self.monitor_thread = threading.Thread(target=self.monitor_foxwq, daemon=True)
            self.monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop monitoring FoxWQ."""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
    
    def save_note(self):
        """Save the current note for the current move."""
        note_content = self.note_text.get("1.0", tk.END).strip()
        
        if not note_content:
            messagebox.showwarning("Empty Note", "Please enter a note before saving.")
            return
        
        if self.current_move == 0:
            messagebox.showwarning("No Move Detected", "No current move detected. Make sure FoxWQ is running with an active game.")
            return
        
        # Save note
        self.game_notes[self.current_move] = {
            'note': note_content,
            'timestamp': datetime.now().isoformat()
        }
        
        # Update display
        self.refresh_notes_display()
        
        # Clear input
        self.clear_note()
    
    def handle_enter_key(self, event):
        """Handle Enter key press in note text field."""
        # Check if Shift is held down
        if event.state & 0x1:  # Shift key is held
            # Allow default behavior (new line)
            return None
        else:
            # Save note and prevent default behavior
            self.save_note()
            return "break"  # Prevent default Enter behavior
    
    def clear_note(self):
        """Clear the note input field."""
        self.note_text.delete("1.0", tk.END)
    
    def refresh_notes_display(self):
        """Refresh the notes display."""
        # Clear existing items
        for item in self.notes_tree.get_children():
            self.notes_tree.delete(item)
        
        # Add notes sorted by move number
        for move_num in sorted(self.game_notes.keys()):
            note_data = self.game_notes[move_num]
            note_preview = note_data['note'][:100] + "..." if len(note_data['note']) > 100 else note_data['note']
            self.notes_tree.insert('', 'end', values=(f"Move {move_num}", note_preview))
    
    def new_game(self):
        """Start tracking a new game."""
        if self.game_notes:
            if not messagebox.askyesno("New Game", "This will clear all current notes. Continue?"):
                return
        
        self.game_notes.clear()
        self.game_info = {
            'start_time': datetime.now(),
            'players': {'black': '', 'white': ''},
            'game_title': ''
        }
        self.current_move = 0
        self.refresh_notes_display()
        self.clear_note()
        
        messagebox.showinfo("New Game", "Started tracking new game.")
    
    def save_notes_to_file(self):
        """Save notes to a JSON file."""
        if not self.game_notes:
            messagebox.showwarning("No Notes", "No notes to save.")
            return
        
        # Generate default filename from game info
        default_filename = self.generate_filename()
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Save Game Notes",
            initialfile=default_filename
        )
        
        if filename:
            try:
                data = {
                    'game_info': self.game_info.copy(),
                    'notes': self.game_notes
                }
                # Convert datetimes to strings for JSON serialization
                if data['game_info']['start_time']:
                    data['game_info']['start_time'] = data['game_info']['start_time'].isoformat()
                
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                messagebox.showinfo("Saved", f"Notes saved to {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save notes: {e}")
    
    def load_notes_from_file(self):
        """Load notes from a JSON file."""
        filename = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Load Game Notes"
        )
        
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                self.game_info = data.get('game_info', {})
                self.game_notes = {int(k): v for k, v in data.get('notes', {}).items()}
                self.refresh_notes_display()
                messagebox.showinfo("Loaded", f"Notes loaded from {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load notes: {e}")
    
    def generate_filename(self, extension="json"):
        """Generate a filename based on game information."""
        # Extract room number from game title
        room_number = None
        if self.game_info['game_title']:
            room_match = re.search(r'Game room (\d+)', self.game_info['game_title'], re.IGNORECASE)
            if room_match:
                room_number = room_match.group(1)
        
        # Generate filename
        if room_number:
            base_name = f"Game_Room_{room_number}"
        else:
            # Fallback to timestamp if no room number found
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            base_name = f"FoxWQ_Game_{timestamp}"
        
        # Add date for uniqueness
        if self.game_info['start_time']:
            if isinstance(self.game_info['start_time'], str):
                # If already a string (from loaded file)
                date_str = self.game_info['start_time'][:10].replace('-', '_')
            else:
                # If datetime object
                date_str = self.game_info['start_time'].strftime("%Y_%m_%d")
            base_name += f"_{date_str}"
        
        return f"{base_name}.{extension}"
    
    def export_notes(self):
        """Export notes to a readable text format."""
        if not self.game_notes:
            messagebox.showwarning("No Notes", "No notes to export.")
            return
        
        # Generate default filename
        default_filename = self.generate_filename("txt")
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Export Game Notes",
            initialfile=default_filename
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write("Go Game Notes\n")
                    f.write("=" * 50 + "\n\n")
                    
                    if self.game_info['game_title']:
                        f.write(f"Game: {self.game_info['game_title']}\n")
                    if self.game_info['start_time']:
                        f.write(f"Date: {self.game_info['start_time']}\n")
                    f.write("\n")
                    
                    for move_num in sorted(self.game_notes.keys()):
                        note_data = self.game_notes[move_num]
                        f.write(f"Move {move_num}:\n")
                        f.write(f"{note_data['note']}\n")
                        f.write(f"(Recorded: {note_data['timestamp']})\n")
                        f.write("-" * 30 + "\n\n")
                
                messagebox.showinfo("Exported", f"Notes exported to {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export notes: {e}")
    
    def run(self):
        """Run the application."""
        try:
            self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
            self.root.mainloop()
        except KeyboardInterrupt:
            self.on_closing()
    
    def on_closing(self):
        """Handle application closing."""
        self.stop_monitoring()
        self.root.destroy()

if __name__ == "__main__":
    # Check if required modules are available
    try:
        import win32gui
        import win32process
        import psutil
    except ImportError as e:
        print(f"Required module not found: {e}")
        print("Please install required packages:")
        print("pip install pywin32 psutil")
        exit(1)
    
    app = GoNotesHelper()
    app.run()
