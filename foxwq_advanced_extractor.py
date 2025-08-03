#!/usr/bin/env python3
"""
FoxWQ Advanced Data Extractor
Enhanced approach to extract player data using multiple methods including cross-process memory access.
"""

import ctypes
from ctypes import wintypes
import win32gui
import win32process
import win32api
import win32con
import psutil
import struct

# Constants for ListView messages
LVM_FIRST = 0x1000
LVM_GETITEMCOUNT = LVM_FIRST + 4
LVM_GETITEMTEXT = LVM_FIRST + 45
LVM_GETITEMTEXTW = LVM_FIRST + 115
LVM_GETITEM = LVM_FIRST + 5
LVM_GETITEMW = LVM_FIRST + 75
LVM_GETCOLUMNCOUNT = LVM_FIRST + 95
LVM_GETCOLUMNWIDTH = LVM_FIRST + 29

# Header control messages
HDM_FIRST = 0x1200
HDM_GETITEMCOUNT = HDM_FIRST + 0
HDM_GETITEMW = HDM_FIRST + 11

# Structure definitions
class LVITEM(ctypes.Structure):
    _fields_ = [
        ("mask", wintypes.UINT),
        ("iItem", wintypes.INT),
        ("iSubItem", wintypes.INT),
        ("state", wintypes.UINT),
        ("stateMask", wintypes.UINT),
        ("pszText", wintypes.LPWSTR),
        ("cchTextMax", wintypes.INT),
        ("iImage", wintypes.INT),
        ("lParam", wintypes.LPARAM),
    ]

class HDITEM(ctypes.Structure):
    _fields_ = [
        ("mask", wintypes.UINT),
        ("cxy", ctypes.c_int),
        ("pszText", wintypes.LPWSTR),
        ("hbm", wintypes.HBITMAP),
        ("cchTextMax", ctypes.c_int),
        ("fmt", ctypes.c_int),
        ("lParam", wintypes.LPARAM),
        ("iImage", ctypes.c_int),
        ("iOrder", ctypes.c_int),
    ]

# Memory access functions
def get_listview_cross_process(hwnd):
    """Extract ListView data using cross-process memory access."""
    try:
        # Get process ID
        thread_id, process_id = win32process.GetWindowThreadProcessId(hwnd)
        
        # Open process with required permissions
        process_handle = win32api.OpenProcess(
            win32con.PROCESS_VM_READ | win32con.PROCESS_VM_WRITE | win32con.PROCESS_VM_OPERATION,
            False,
            process_id
        )
        
        if not process_handle:
            print("Failed to open process")
            return []
        
        # Get item count
        item_count = ctypes.windll.user32.SendMessageW(hwnd, LVM_GETITEMCOUNT, 0, 0)
        print(f"ListView item count: {item_count}")
        
        if item_count == 0:
            win32api.CloseHandle(process_handle)
            return []
        
        # Allocate memory in target process
        buffer_size = 1024
        remote_buffer = win32api.VirtualAllocEx(
            process_handle, 
            None, 
            buffer_size,
            win32con.MEM_COMMIT,
            win32con.PAGE_READWRITE
        )
        
        if not remote_buffer:
            print("Failed to allocate remote memory")
            win32api.CloseHandle(process_handle)
            return []
        
        # Allocate memory for LVITEM structure
        lvitem_size = ctypes.sizeof(LVITEM)
        remote_lvitem = win32api.VirtualAllocEx(
            process_handle,
            None,
            lvitem_size,
            win32con.MEM_COMMIT,
            win32con.PAGE_READWRITE
        )
        
        if not remote_lvitem:
            print("Failed to allocate remote LVITEM memory")
            win32api.VirtualFreeEx(process_handle, remote_buffer, 0, win32con.MEM_RELEASE)
            win32api.CloseHandle(process_handle)
            return []
        
        player_names = []
        
        # Try to extract items
        for item_index in range(min(item_count, 50)):  # Limit to 50 items for safety
            try:
                # Create LVITEM structure
                lvi = LVITEM()
                lvi.mask = 0x0001  # LVIF_TEXT
                lvi.iItem = item_index
                lvi.iSubItem = 0  # First column
                lvi.pszText = remote_buffer
                lvi.cchTextMax = buffer_size // 2  # Unicode characters
                
                # Write LVITEM to remote process
                bytes_written = ctypes.c_size_t()
                success = ctypes.windll.kernel32.WriteProcessMemory(
                    process_handle,
                    remote_lvitem,
                    ctypes.byref(lvi),
                    lvitem_size,
                    ctypes.byref(bytes_written)
                )
                
                if not success:
                    continue
                
                # Send message to get item text
                result = ctypes.windll.user32.SendMessageW(hwnd, LVM_GETITEMW, 0, remote_lvitem)
                
                if result:
                    # Read the text from remote buffer
                    local_buffer = ctypes.create_unicode_buffer(buffer_size // 2)
                    bytes_read = ctypes.c_size_t()
                    success = ctypes.windll.kernel32.ReadProcessMemory(
                        process_handle,
                        remote_buffer,
                        local_buffer,
                        buffer_size,
                        ctypes.byref(bytes_read)
                    )
                    
                    if success and local_buffer.value:
                        player_name = local_buffer.value.strip()
                        if player_name and len(player_name) > 1:
                            player_names.append(player_name)
                            print(f"Found player: {player_name}")
                
            except Exception as e:
                print(f"Error processing item {item_index}: {e}")
        
        # Cleanup
        win32api.VirtualFreeEx(process_handle, remote_buffer, 0, win32con.MEM_RELEASE)
        win32api.VirtualFreeEx(process_handle, remote_lvitem, 0, win32con.MEM_RELEASE)
        win32api.CloseHandle(process_handle)
        
        return player_names
        
    except Exception as e:
        print(f"Cross-process extraction failed: {e}")
        return []

def get_header_info(listview_hwnd):
    """Get column header information."""
    try:
        # Find header control
        header_hwnd = ctypes.windll.user32.SendMessageW(listview_hwnd, 0x101F, 0, 0)  # LVM_GETHEADER
        
        if header_hwnd:
            # Get column count
            col_count = ctypes.windll.user32.SendMessageW(header_hwnd, HDM_GETITEMCOUNT, 0, 0)
            print(f"ListView has {col_count} columns")
            
            return col_count
        else:
            print("No header control found")
            return 0
            
    except Exception as e:
        print(f"Header info extraction failed: {e}")
        return 0

def analyze_all_listviews(main_hwnd):
    """Find and analyze all ListView controls in the application."""
    listviews = []
    
    def enum_child_proc(hwnd, lParam):
        class_name = win32gui.GetClassName(hwnd)
        if class_name == 'SysListView32':
            try:
                rect = win32gui.GetWindowRect(hwnd)
                visible = win32gui.IsWindowVisible(hwnd)
                enabled = win32gui.IsWindowEnabled(hwnd)
                
                listviews.append({
                    'hwnd': hwnd,
                    'rect': rect,
                    'visible': visible,
                    'enabled': enabled,
                    'size': (rect[2] - rect[0], rect[3] - rect[1])
                })
            except:
                pass
        return True
    
    # Recursively find all ListView controls
    def enum_all_children(parent_hwnd):
        win32gui.EnumChildWindows(parent_hwnd, enum_child_proc, None)
        
        # Also enumerate children of children
        def enum_for_children(child_hwnd, param):
            win32gui.EnumChildWindows(child_hwnd, enum_child_proc, None)
            return True
        
        win32gui.EnumChildWindows(parent_hwnd, enum_for_children, None)
    
    enum_all_children(main_hwnd)
    return listviews

def main():
    print("FoxWQ Advanced Data Extractor")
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
    
    # Find all ListView controls
    print("\nSearching for all ListView controls...")
    listviews = analyze_all_listviews(main_window['hwnd'])
    
    if not listviews:
        print("No ListView controls found!")
        return
    
    print(f"Found {len(listviews)} ListView controls:")
    
    all_players = []
    
    for i, lv in enumerate(listviews):
        print(f"\n--- ListView {i+1} ---")
        print(f"HWND: {lv['hwnd']}")
        print(f"Visible: {lv['visible']}, Enabled: {lv['enabled']}")
        print(f"Size: {lv['size'][0]}x{lv['size'][1]}")
        print(f"Position: ({lv['rect'][0]}, {lv['rect'][1]})")
        
        # Get basic item count
        item_count = ctypes.windll.user32.SendMessageW(lv['hwnd'], LVM_GETITEMCOUNT, 0, 0)
        print(f"Item count: {item_count}")
        
        # Get column information
        col_count = get_header_info(lv['hwnd'])
        
        if item_count > 0:
            print("Attempting cross-process data extraction...")
            players = get_listview_cross_process(lv['hwnd'])
            
            if players:
                print(f"Extracted {len(players)} player names:")
                for player in players:
                    print(f"  - {player}")
                all_players.extend(players)
            else:
                print("No player data extracted from this ListView")
    
    print(f"\n{'='*50}")
    print("FINAL RESULTS")
    print(f"{'='*50}")
    
    if all_players:
        unique_players = list(set(all_players))  # Remove duplicates
        print(f"Found {len(unique_players)} unique player names:")
        for player in unique_players:
            print(f"  • {player}")
    else:
        print("No player names were successfully extracted.")

if __name__ == "__main__":
    main()
