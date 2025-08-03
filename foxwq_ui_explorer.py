#!/usr/bin/env python3
"""
FoxWQ UI Explorer
Enumerate all UI elements in FoxWQ to find player names and other useful information.
"""

import win32gui
import win32con
import win32api
import win32process
import psutil
import re

def enum_child_windows(parent_hwnd, window_list):
    """Enumerate all child windows of a parent window."""
    def enum_func(hwnd, param):
        window_text = win32gui.GetWindowText(hwnd)
        class_name = win32gui.GetClassName(hwnd)
        if window_text.strip() or class_name:
            window_list.append({
                'hwnd': hwnd,
                'text': window_text,
                'class': class_name,
                'visible': win32gui.IsWindowVisible(hwnd),
                'enabled': win32gui.IsWindowEnabled(hwnd)
            })
        return True
    
    win32gui.EnumChildWindows(parent_hwnd, enum_func, None)
    return window_list

def find_foxwq_windows():
    """Find all FoxWQ windows."""
    foxwq_windows = []
    
    def enum_windows_callback(hwnd, windows):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            class_name = win32gui.GetClassName(hwnd)
            
            # Get process info
            try:
                _, process_id = win32process.GetWindowThreadProcessId(hwnd)
                process = psutil.Process(process_id)
                process_name = process.name().lower()
                
                if 'foxwq' in process_name or 'foxwq' in title.lower():
                    windows.append({
                        'hwnd': hwnd,
                        'title': title,
                        'class': class_name,
                        'process_name': process_name,
                        'process_id': process_id
                    })
            except:
                pass
        return True
    
    win32gui.EnumWindows(enum_windows_callback, foxwq_windows)
    return foxwq_windows

def get_window_text_recursive(hwnd, level=0, max_level=3):
    """Recursively get text from window and all its children."""
    if level > max_level:
        return []
    
    results = []
    window_text = win32gui.GetWindowText(hwnd)
    class_name = win32gui.GetClassName(hwnd)
    
    if window_text.strip():
        results.append({
            'level': level,
            'hwnd': hwnd,
            'text': window_text,
            'class': class_name,
            'visible': win32gui.IsWindowVisible(hwnd)
        })
    
    # Enumerate child windows
    child_windows = []
    enum_child_windows(hwnd, child_windows)
    
    for child in child_windows:
        child_results = get_window_text_recursive(child['hwnd'], level + 1, max_level)
        results.extend(child_results)
    
    return results

def analyze_text_for_players(text_list):
    """Analyze collected text for potential player names."""
    potential_players = []
    
    # Common patterns for player names in Go applications
    patterns = [
        r'[A-Za-z][A-Za-z0-9_]{2,15}',  # Username-like patterns
        r'Black:\s*([A-Za-z][A-Za-z0-9_]{2,15})',  # "Black: PlayerName"
        r'White:\s*([A-Za-z][A-Za-z0-9_]{2,15})',  # "White: PlayerName"
        r'vs\s+([A-Za-z][A-Za-z0-9_]{2,15})',     # "PlayerA vs PlayerB"
        r'([A-Za-z][A-Za-z0-9_]{2,15})\s+vs',     # "PlayerA vs PlayerB"
    ]
    
    for item in text_list:
        text = item['text']
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if len(match) >= 3 and len(match) <= 20:  # Reasonable name length
                    potential_players.append({
                        'name': match,
                        'source_text': text,
                        'window_class': item['class'],
                        'confidence': 'medium'
                    })
    
    return potential_players

def main():
    print("FoxWQ UI Explorer")
    print("=" * 50)
    
    # Find FoxWQ windows
    foxwq_windows = find_foxwq_windows()
    
    if not foxwq_windows:
        print("No FoxWQ windows found!")
        return
    
    print(f"Found {len(foxwq_windows)} FoxWQ window(s):")
    for i, window in enumerate(foxwq_windows):
        print(f"  {i+1}. PID: {window['process_id']}, Title: {window['title']}")
    
    print("\n" + "=" * 50)
    
    all_text_elements = []
    
    # Analyze each FoxWQ window
    for window in foxwq_windows:
        print(f"\nAnalyzing window: {window['title']}")
        print("-" * 40)
        
        # Get all text elements from this window
        text_elements = get_window_text_recursive(window['hwnd'])
        all_text_elements.extend(text_elements)
        
        print(f"Found {len(text_elements)} text elements:")
        
        # Group by level for better readability
        by_level = {}
        for element in text_elements:
            level = element['level']
            if level not in by_level:
                by_level[level] = []
            by_level[level].append(element)
        
        for level in sorted(by_level.keys()):
            print(f"\n  Level {level}:")
            for element in by_level[level]:
                indent = "    " * (level + 1)
                visible = "👁" if element['visible'] else "👁‍🗨"
                print(f"{indent}{visible} [{element['class']}] {repr(element['text'])}")
    
    print("\n" + "=" * 50)
    print("PLAYER NAME ANALYSIS")
    print("=" * 50)
    
    # Analyze for potential player names
    potential_players = analyze_text_for_players(all_text_elements)
    
    if potential_players:
        print("Potential player names found:")
        for player in potential_players:
            print(f"  • {player['name']}")
            print(f"    Source: {repr(player['source_text'])}")
            print(f"    Class: {player['window_class']}")
            print()
    else:
        print("No obvious player names detected in UI elements.")
    
    print("\nAll unique text elements:")
    unique_texts = set()
    for element in all_text_elements:
        text = element['text'].strip()
        if text and len(text) > 1:
            unique_texts.add(text)
    
    for text in sorted(unique_texts):
        print(f"  • {repr(text)}")

if __name__ == "__main__":
    main()
