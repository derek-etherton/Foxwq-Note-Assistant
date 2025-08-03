#!/usr/bin/env python3
"""
FoxWQ Panel Explorer
Deep dive into specific UI panels to extract player information and other data.
"""

import win32gui
import win32con
import win32api
import win32process
import psutil
import re
import ctypes
from ctypes import wintypes
import struct

def get_window_text_extended(hwnd):
    """Get window text using multiple methods."""
    texts = []
    
    # Method 1: Standard GetWindowText
    try:
        text = win32gui.GetWindowText(hwnd)
        if text.strip():
            texts.append(("GetWindowText", text))
    except:
        pass
    
    # Method 2: WM_GETTEXT message
    try:
        length = win32gui.SendMessage(hwnd, win32con.WM_GETTEXTLENGTH, 0, 0)
        if length > 0:
            buffer = ctypes.create_unicode_buffer(length + 1)
            win32gui.SendMessage(hwnd, win32con.WM_GETTEXT, length + 1, buffer)
            text = buffer.value
            if text.strip():
                texts.append(("WM_GETTEXT", text))
    except:
        pass
    
    # Method 3: Get control text (for edit controls, etc.)
    try:
        class_name = win32gui.GetClassName(hwnd)
        if class_name in ['Edit', 'Static', 'Button']:
            # Try to get control-specific text
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buffer = ctypes.create_unicode_buffer(length + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, buffer, length + 1)
                text = buffer.value
                if text.strip():
                    texts.append(("Control Text", text))
    except:
        pass
    
    return texts

def get_window_rect_info(hwnd):
    """Get detailed window positioning and size info."""
    try:
        rect = win32gui.GetWindowRect(hwnd)
        client_rect = win32gui.GetClientRect(hwnd)
        return {
            'window_rect': rect,
            'client_rect': client_rect,
            'width': rect[2] - rect[0],
            'height': rect[3] - rect[1],
            'visible': win32gui.IsWindowVisible(hwnd),
            'enabled': win32gui.IsWindowEnabled(hwnd)
        }
    except:
        return None

def enumerate_all_children(parent_hwnd, target_class_names=None, max_depth=10):
    """Recursively enumerate all child windows with detailed info."""
    results = []
    
    def enum_child_recursive(hwnd, depth=0):
        if depth > max_depth:
            return
        
        try:
            class_name = win32gui.GetClassName(hwnd)
            
            # If we're looking for specific classes, filter here
            if target_class_names and not any(target in class_name for target in target_class_names):
                # Still recurse into children even if parent doesn't match
                pass
            else:
                # Get all available text using different methods
                texts = get_window_text_extended(hwnd)
                rect_info = get_window_rect_info(hwnd)
                
                window_info = {
                    'hwnd': hwnd,
                    'class_name': class_name,
                    'texts': texts,
                    'rect_info': rect_info,
                    'depth': depth,
                    'has_children': False
                }
                
                # Check if this window has children
                child_count = 0
                def count_children(child_hwnd, param):
                    nonlocal child_count
                    child_count += 1
                    return True
                
                try:
                    win32gui.EnumChildWindows(hwnd, count_children, None)
                    window_info['has_children'] = child_count > 0
                    window_info['child_count'] = child_count
                except:
                    pass
                
                results.append(window_info)
            
            # Recurse into children
            def enum_func(child_hwnd, param):
                enum_child_recursive(child_hwnd, depth + 1)
                return True
            
            win32gui.EnumChildWindows(hwnd, enum_func, None)
            
        except Exception as e:
            print(f"Error processing window {hwnd}: {e}")
    
    enum_child_recursive(parent_hwnd, 0)
    return results

def find_specific_panels(foxwq_hwnd, panel_names):
    """Find specific panels by name."""
    found_panels = []
    
    def enum_func(hwnd, param):
        try:
            class_name = win32gui.GetClassName(hwnd)
            window_text = win32gui.GetWindowText(hwnd)
            
            for panel_name in panel_names:
                if panel_name.lower() in class_name.lower() or panel_name.lower() in window_text.lower():
                    found_panels.append({
                        'hwnd': hwnd,
                        'class_name': class_name,
                        'window_text': window_text,
                        'panel_type': panel_name
                    })
        except:
            pass
        return True
    
    win32gui.EnumChildWindows(foxwq_hwnd, enum_func, None)
    return found_panels

def analyze_panel_content(panel_hwnd, panel_name):
    """Deep analysis of a specific panel."""
    print(f"\n{'='*60}")
    print(f"ANALYZING PANEL: {panel_name}")
    print(f"HWND: {panel_hwnd}")
    print(f"{'='*60}")
    
    # Get basic info
    try:
        class_name = win32gui.GetClassName(panel_hwnd)
        rect = win32gui.GetWindowRect(panel_hwnd)
        print(f"Class: {class_name}")
        print(f"Position: {rect}")
        print(f"Visible: {win32gui.IsWindowVisible(panel_hwnd)}")
        print(f"Enabled: {win32gui.IsWindowEnabled(panel_hwnd)}")
    except Exception as e:
        print(f"Error getting basic info: {e}")
    
    # Get all text content using multiple methods
    texts = get_window_text_extended(panel_hwnd)
    if texts:
        print(f"\nDirect text content:")
        for method, text in texts:
            print(f"  {method}: {repr(text)}")
    
    # Enumerate all children with detailed analysis
    print(f"\nChild elements analysis:")
    children = enumerate_all_children(panel_hwnd, max_depth=5)
    
    if not children:
        print("  No child elements found")
        return []
    
    print(f"  Found {len(children)} child elements:")
    
    potential_player_data = []
    
    for i, child in enumerate(children):
        print(f"\n  Child {i+1}:")
        print(f"    Class: {child['class_name']}")
        print(f"    Depth: {child['depth']}")
        print(f"    Children: {child['child_count'] if 'child_count' in child else 'Unknown'}")
        
        if child['texts']:
            print(f"    Text content:")
            for method, text in child['texts']:
                print(f"      {method}: {repr(text)}")
                
                # Analyze text for potential player names
                if text.strip() and len(text.strip()) > 2:
                    # Look for username-like patterns
                    if re.match(r'^[A-Za-z][A-Za-z0-9_]{2,15}$', text.strip()):
                        potential_player_data.append({
                            'text': text.strip(),
                            'method': method,
                            'class': child['class_name'],
                            'confidence': 'high'
                        })
                    # Look for text that might contain player info
                    elif any(keyword in text.lower() for keyword in ['player', 'black', 'white', 'vs', '对']):
                        potential_player_data.append({
                            'text': text.strip(),
                            'method': method,
                            'class': child['class_name'],
                            'confidence': 'medium'
                        })
        
        if child['rect_info']:
            rect = child['rect_info']
            print(f"    Position: ({rect['window_rect'][0]}, {rect['window_rect'][1]}) Size: {rect['width']}x{rect['height']}")
    
    return potential_player_data

def main():
    print("FoxWQ Panel Explorer - Deep Dive Analysis")
    print("=" * 60)
    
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
    
    # Target panels to analyze
    target_panels = [
        'CRoomPlayerListPanel',
        'CRoomInfoPanel', 
        'CChessboardPanel',
        'RoomChatPanel',
        'PlayerList',
        'GameInfo'
    ]
    
    # Find specific panels
    print(f"\nSearching for target panels...")
    found_panels = find_specific_panels(main_window['hwnd'], target_panels)
    
    if not found_panels:
        print("No target panels found. Analyzing all child windows...")
        # Fallback: analyze all children
        all_children = enumerate_all_children(main_window['hwnd'], max_depth=3)
        print(f"Found {len(all_children)} total child elements")
        
        # Focus on elements that might contain player data
        interesting_classes = ['Static', 'Edit', 'ListBox', 'ListView', 'TreeView']
        for child in all_children:
            if any(cls in child['class_name'] for cls in interesting_classes):
                if child['texts']:
                    print(f"\nInteresting element: {child['class_name']}")
                    for method, text in child['texts']:
                        print(f"  {method}: {repr(text)}")
    else:
        print(f"Found {len(found_panels)} target panels:")
        
        all_potential_players = []
        
        for panel in found_panels:
            print(f"  - {panel['panel_type']}: {panel['class_name']}")
            
            # Deep analyze each panel
            potential_players = analyze_panel_content(panel['hwnd'], panel['panel_type'])
            all_potential_players.extend(potential_players)
        
        # Summary of potential player data
        print(f"\n{'='*60}")
        print("POTENTIAL PLAYER DATA SUMMARY")
        print(f"{'='*60}")
        
        if all_potential_players:
            print("Found potential player information:")
            for player_data in all_potential_players:
                print(f"  • {player_data['text']} (confidence: {player_data['confidence']})")
                print(f"    Source: {player_data['class']} via {player_data['method']}")
        else:
            print("No obvious player names detected in analyzed panels.")

if __name__ == "__main__":
    main()
