#!/usr/bin/env python3
"""
FoxWQ Comprehensive Text Extractor
Search entire window for any text elements, including custom controls and web elements.
"""

import win32gui
import win32process
import win32con
import psutil
import ctypes
from ctypes import wintypes
import re

def get_all_possible_text(hwnd):
    """Extract text using every possible method."""
    texts = []
    
    try:
        # Method 1: Standard GetWindowText
        text = win32gui.GetWindowText(hwnd)
        if text.strip():
            texts.append(("GetWindowText", text))
    except:
        pass
    
    try:
        # Method 2: WM_GETTEXT message
        length = win32gui.SendMessage(hwnd, win32con.WM_GETTEXTLENGTH, 0, 0)
        if length > 0:
            buffer = ctypes.create_unicode_buffer(length + 1)
            win32gui.SendMessage(hwnd, win32con.WM_GETTEXT, length + 1, buffer)
            text = buffer.value
            if text.strip():
                texts.append(("WM_GETTEXT", text))
    except:
        pass
    
    try:
        # Method 3: Direct API call
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        if length > 0:
            buffer = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buffer, length + 1)
            text = buffer.value
            if text.strip():
                texts.append(("Direct API", text))
    except:
        pass
    
    return texts

def comprehensive_scan(main_hwnd):
    """Perform comprehensive scan of all elements."""
    all_elements = []
    
    def enum_all_windows(hwnd, lParam):
        try:
            class_name = win32gui.GetClassName(hwnd)
            rect = win32gui.GetWindowRect(hwnd)
            visible = win32gui.IsWindowVisible(hwnd)
            enabled = win32gui.IsWindowEnabled(hwnd)
            
            # Get all possible text
            texts = get_all_possible_text(hwnd)
            
            # Store element regardless of whether it has text
            element = {
                'hwnd': hwnd,
                'class_name': class_name,
                'texts': texts,
                'rect': rect,
                'visible': visible,
                'enabled': enabled,
                'size': (rect[2] - rect[0], rect[3] - rect[1])
            }
            
            all_elements.append(element)
            
        except Exception as e:
            pass
        
        return True
    
    # Scan main window and all children recursively
    def scan_recursive(parent_hwnd, depth=0, max_depth=10):
        if depth > max_depth:
            return
        
        # Add parent to scan
        enum_all_windows(parent_hwnd, None)
        
        # Scan all children
        win32gui.EnumChildWindows(parent_hwnd, enum_all_windows, None)
        
        # Recursively scan children of children
        def scan_deeper(child_hwnd, param):
            scan_recursive(child_hwnd, depth + 1, max_depth)
            return True
        
        if depth < max_depth:
            win32gui.EnumChildWindows(parent_hwnd, scan_deeper, None)
    
    scan_recursive(main_hwnd)
    return all_elements

def find_interesting_elements(elements):
    """Find elements that might contain player names."""
    interesting = []
    
    # Patterns that might indicate player names or usernames
    name_indicators = [
        r'^[A-Za-z][A-Za-z0-9_\-\.]{2,20}$',  # Standard username
        r'^[A-Za-z\u4e00-\u9fff][A-Za-z0-9_\-\.\u4e00-\u9fff]{1,20}$',  # With Chinese
        r'.*[Vv][Ss].*',  # Contains "vs"
        r'.*\b\d{1,2}[dDkK]\b.*',  # Contains rank like "9D"
    ]
    
    for element in elements:
        # Check if element has interesting text
        for method, text in element['texts']:
            text = text.strip()
            if not text:
                continue
            
            # Skip obvious system/UI text
            if text.lower() in ['croominfopanel', 'croomplayerlistpanel', 'cchessboardpanel', 
                               'button', 'static', 'edit', 'panel']:
                continue
            
            # Check against patterns
            for pattern in name_indicators:
                if re.match(pattern, text) or re.search(pattern, text):
                    interesting.append({
                        'element': element,
                        'text': text,
                        'method': method,
                        'pattern_matched': pattern
                    })
                    break
            
            # Also include short text that might be names
            if 3 <= len(text) <= 25 and not any(char in text for char in ['/', '\\', ':', '*', '?', '"', '<', '>', '|']):
                # Additional check for likely username characters
                if re.match(r'^[A-Za-z\u4e00-\u9fff][A-Za-z0-9_\-\.\u4e00-\u9fff\s]*$', text):
                    interesting.append({
                        'element': element,
                        'text': text,
                        'method': method,
                        'pattern_matched': 'potential_name'
                    })
    
    return interesting

def analyze_by_position(elements):
    """Group elements by their position to find player info areas."""
    # Group by approximate position
    position_groups = {}
    
    for element in elements:
        if not element['texts']:
            continue
        
        rect = element['rect']
        # Create position key based on approximate location
        pos_key = f"{rect[0]//100}_{rect[1]//100}"
        
        if pos_key not in position_groups:
            position_groups[pos_key] = []
        
        position_groups[pos_key].append(element)
    
    return position_groups

def main():
    print("FoxWQ Comprehensive Text Extractor")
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
    
    # Comprehensive scan
    print("\nPerforming comprehensive scan...")
    all_elements = comprehensive_scan(main_window['hwnd'])
    
    print(f"Found {len(all_elements)} total elements")
    
    # Filter to elements with text
    text_elements = [e for e in all_elements if e['texts']]
    print(f"Elements with text: {len(text_elements)}")
    
    # Show all text elements
    print("\nAll text elements found:")
    for i, element in enumerate(text_elements):
        print(f"\nElement {i+1}: {element['class_name']}")
        print(f"  HWND: {element['hwnd']}")
        print(f"  Position: {element['rect']}")
        print(f"  Visible: {element['visible']}, Size: {element['size']}")
        for method, text in element['texts']:
            print(f"  {method}: {repr(text)}")
    
    # Find interesting elements
    print(f"\n{'='*50}")
    print("INTERESTING ELEMENTS ANALYSIS")
    print(f"{'='*50}")
    
    interesting = find_interesting_elements(all_elements)
    
    if interesting:
        print(f"Found {len(interesting)} potentially interesting elements:")
        for item in interesting:
            element = item['element']
            print(f"\n• Text: {repr(item['text'])}")
            print(f"  Method: {item['method']}")
            print(f"  Pattern: {item['pattern_matched']}")
            print(f"  Class: {element['class_name']}")
            print(f"  Position: {element['rect']}")
            print(f"  Visible: {element['visible']}")
    else:
        print("No obviously interesting elements found.")
    
    # Analyze by position
    print(f"\n{'='*50}")
    print("POSITION-BASED ANALYSIS")
    print(f"{'='*50}")
    
    position_groups = analyze_by_position(all_elements)
    
    for pos_key, group in position_groups.items():
        if len(group) > 1:  # Only show groups with multiple elements
            print(f"\nPosition group {pos_key}:")
            for element in group:
                for method, text in element['texts']:
                    print(f"  {element['class_name']}: {repr(text)}")

if __name__ == "__main__":
    main()
