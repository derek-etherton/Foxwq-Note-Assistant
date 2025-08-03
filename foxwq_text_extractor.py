#!/usr/bin/env python3
"""
FoxWQ Text Elements Extractor
Target Static text elements and other UI controls to find player names and game information.
"""

import win32gui
import win32process
import win32con
import psutil
import ctypes
from ctypes import wintypes
import re

def get_all_text_elements(hwnd, target_area=None):
    """Extract text from all possible UI elements."""
    text_elements = []
    
    def enum_child_proc(child_hwnd, lParam):
        try:
            class_name = win32gui.GetClassName(child_hwnd)
            
            # Get window position to filter by area if specified
            rect = win32gui.GetWindowRect(child_hwnd)
            visible = win32gui.IsWindowVisible(child_hwnd)
            enabled = win32gui.IsWindowEnabled(child_hwnd)
            
            # Skip if target area specified and window is outside it
            if target_area:
                if (rect[0] < target_area['left'] or rect[1] < target_area['top'] or 
                    rect[2] > target_area['right'] or rect[3] > target_area['bottom']):
                    return True
            
            # Try multiple methods to get text
            texts = []
            
            # Method 1: Standard GetWindowText
            try:
                text = win32gui.GetWindowText(child_hwnd)
                if text.strip():
                    texts.append(("GetWindowText", text))
            except:
                pass
            
            # Method 2: WM_GETTEXT message
            try:
                length = win32gui.SendMessage(child_hwnd, win32con.WM_GETTEXTLENGTH, 0, 0)
                if length > 0:
                    buffer = ctypes.create_unicode_buffer(length + 1)
                    win32gui.SendMessage(child_hwnd, win32con.WM_GETTEXT, length + 1, buffer)
                    text = buffer.value
                    if text.strip():
                        texts.append(("WM_GETTEXT", text))
            except:
                pass
            
            # Method 3: Control-specific text extraction for Static controls
            if class_name == 'Static':
                try:
                    length = ctypes.windll.user32.GetWindowTextLengthW(child_hwnd)
                    if length > 0:
                        buffer = ctypes.create_unicode_buffer(length + 1)
                        ctypes.windll.user32.GetWindowTextW(child_hwnd, buffer, length + 1)
                        text = buffer.value
                        if text.strip():
                            texts.append(("Static Control", text))
                except:
                    pass
            
            # Store element info if it has text or is a relevant control type
            if texts or class_name in ['Static', 'Edit', 'Button', 'Label']:
                text_elements.append({
                    'hwnd': child_hwnd,
                    'class_name': class_name,
                    'texts': texts,
                    'rect': rect,
                    'visible': visible,
                    'enabled': enabled,
                    'size': (rect[2] - rect[0], rect[3] - rect[1])
                })
        
        except Exception as e:
            pass
        
        return True
    
    # Enumerate all child windows recursively
    def enum_recursive(parent_hwnd, depth=0, max_depth=5):
        if depth > max_depth:
            return
        
        win32gui.EnumChildWindows(parent_hwnd, enum_child_proc, None)
        
        # Also enumerate children of children
        def enum_for_deeper_children(child_hwnd, param):
            enum_recursive(child_hwnd, depth + 1, max_depth)
            return True
        
        if depth < max_depth:
            win32gui.EnumChildWindows(parent_hwnd, enum_for_deeper_children, None)
    
    enum_recursive(hwnd)
    return text_elements

def analyze_text_for_players(text_elements):
    """Analyze text elements to identify potential player names and game info."""
    potential_players = []
    game_info = {}
    
    # Patterns for player names (Go usernames are often alphanumeric with some special chars)
    username_patterns = [
        r'^[A-Za-z][A-Za-z0-9_\-\.]{2,20}$',  # Standard username pattern
        r'^[A-Za-z\u4e00-\u9fff][A-Za-z0-9_\-\.\u4e00-\u9fff]{1,20}$',  # Include Chinese characters
    ]
    
    # Patterns for ranks
    rank_pattern = r'\b(\d{1,2}[dDkK])\b'
    
    # Patterns for game info
    komi_pattern = r'(\d+\.?\d*)\s*[Kk]omi'
    time_pattern = r'(\d+)\s*min'
    
    for element in text_elements:
        for method, text in element['texts']:
            text = text.strip()
            
            if not text or len(text) < 2:
                continue
            
            # Check for player names
            for pattern in username_patterns:
                if re.match(pattern, text):
                    # Additional filtering to avoid false positives
                    if (len(text) >= 3 and len(text) <= 20 and 
                        not text.lower() in ['button', 'static', 'edit', 'panel', 'room', 'game']):
                        potential_players.append({
                            'name': text,
                            'source': f"{element['class_name']} via {method}",
                            'position': element['rect'],
                            'confidence': 'high' if len(text) >= 4 else 'medium'
                        })
            
            # Check for ranks
            rank_matches = re.findall(rank_pattern, text)
            if rank_matches:
                game_info.setdefault('ranks', []).extend(rank_matches)
            
            # Check for komi
            komi_matches = re.findall(komi_pattern, text)
            if komi_matches:
                game_info['komi'] = komi_matches[0]
            
            # Check for time settings
            time_matches = re.findall(time_pattern, text)
            if time_matches:
                game_info.setdefault('time_settings', []).extend(time_matches)
            
            # Check for vs pattern (player1 vs player2)
            vs_match = re.search(r'([A-Za-z\u4e00-\u9fff][A-Za-z0-9_\-\.\u4e00-\u9fff]{2,15})\s+[Vv][Ss]\s+([A-Za-z\u4e00-\u9fff][A-Za-z0-9_\-\.\u4e00-\u9fff]{2,15})', text)
            if vs_match:
                potential_players.extend([
                    {
                        'name': vs_match.group(1),
                        'source': f"{element['class_name']} via {method} (VS pattern)",
                        'position': element['rect'],
                        'confidence': 'high'
                    },
                    {
                        'name': vs_match.group(2),
                        'source': f"{element['class_name']} via {method} (VS pattern)",
                        'position': element['rect'],
                        'confidence': 'high'
                    }
                ])
    
    return potential_players, game_info

def focus_on_player_area(main_hwnd):
    """Focus on the top-right area where player info is displayed."""
    try:
        # Get main window dimensions
        main_rect = win32gui.GetWindowRect(main_hwnd)
        width = main_rect[2] - main_rect[0]
        height = main_rect[3] - main_rect[1]
        
        # Define player info area (top-right portion)
        player_area = {
            'left': main_rect[0] + int(width * 0.6),  # Right 40% of screen
            'top': main_rect[1],
            'right': main_rect[2],
            'bottom': main_rect[1] + int(height * 0.4)  # Top 40% of screen
        }
        
        print(f"Focusing on player area: {player_area}")
        return player_area
    except:
        return None

def main():
    print("FoxWQ Text Elements Extractor")
    print("=" * 50)
    
    # Find FoxWQ main window
    foxwq_windows = []
    def enum_windows_callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            try:
                _, process_id = win32process.GetWindowThreadProcessId(hwnd)
                process = psutil.Process(process_id)
                process_name = process.name().lower()
                
                if 'foxwq' in process_name and 'move' in title.lower():
                    windows.append({
                        'hwnd': hwnd,
                        'title': title,
                        'process_id': process_id
                    })
            except:
                pass
        return True
    
    win32gui.EnumWindows(enum_windows_callback, foxwq_windows)
    
    if not foxwq_windows:
        print("No active FoxWQ game windows found!")
        return
    
    main_window = foxwq_windows[0]
    print(f"Analyzing FoxWQ window: {main_window['title']}")
    
    # Focus on player area
    player_area = focus_on_player_area(main_window['hwnd'])
    
    # Extract all text elements
    print("\nExtracting text elements...")
    text_elements = get_all_text_elements(main_window['hwnd'], player_area)
    
    print(f"Found {len(text_elements)} text elements in the target area")
    
    # Show all text elements for debugging
    print("\nAll text elements found:")
    for i, element in enumerate(text_elements):
        if element['texts']:
            print(f"\nElement {i+1}: {element['class_name']}")
            print(f"  Position: {element['rect']}")
            print(f"  Visible: {element['visible']}, Size: {element['size']}")
            for method, text in element['texts']:
                print(f"  {method}: {repr(text)}")
    
    # Analyze for player names and game info
    print(f"\n{'='*50}")
    print("PLAYER NAME ANALYSIS")
    print(f"{'='*50}")
    
    potential_players, game_info = analyze_text_for_players(text_elements)
    
    if potential_players:
        print("Potential player names found:")
        unique_players = {}
        for player in potential_players:
            name = player['name']
            if name not in unique_players or unique_players[name]['confidence'] == 'medium':
                unique_players[name] = player
        
        for name, player in unique_players.items():
            print(f"  • {name} (confidence: {player['confidence']})")
            print(f"    Source: {player['source']}")
            print(f"    Position: {player['position']}")
        
        # Create filename suggestion
        if len(unique_players) >= 2:
            player_names = list(unique_players.keys())[:2]
            suggested_filename = f"{player_names[0]}_vs_{player_names[1]}"
            print(f"\nSuggested filename: {suggested_filename}")
    else:
        print("No obvious player names detected.")
    
    if game_info:
        print(f"\nGame information found:")
        for key, value in game_info.items():
            print(f"  {key}: {value}")

if __name__ == "__main__":
    main()
