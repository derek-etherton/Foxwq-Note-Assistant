#!/usr/bin/env python3
"""
FoxWQ ListView Data Extractor
Extract player names and other information from SysListView32 controls in the CRoomPlayerListPanel.
"""

import ctypes
from ctypes import wintypes
import win32gui
import win32process
import psutil
import struct

# Constants
LVM_FIRST = 0x1000
LVM_GETITEMCOUNT = LVM_FIRST + 4
LVM_GETITEMTEXT = LVM_FIRST + 45

# Setup structures and functions
class LVITEMW(ctypes.Structure):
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
        ("iIndent", wintypes.INT),
        ("iGroupId", wintypes.INT),
        ("cColumns", wintypes.UINT),
        ("puColumns", wintypes.PUINT),
        ("piColFmt", wintypes.PINT),
        ("iGroup", wintypes.INT)
    ]

LVM_GETITEMTEXTW = LVM_GETITEMTEXT

# Function to get ListView item count
get_item_count = ctypes.windll.user32.SendMessageW

# Function to get ListView item text
def get_listview_item_text(hwnd, item_index, sub_item_index):
    buffer_size = 1024
    buffer = ctypes.create_unicode_buffer(buffer_size)
    lvi = LVITEMW()
    lvi.iSubItem = sub_item_index
    lvi.pszText = ctypes.cast(buffer, wintypes.LPWSTR)
    lvi.cchTextMax = buffer_size
    send_message = ctypes.windll.user32.SendMessageW
    send_message(hwnd, LVM_GETITEMTEXTW, item_index, ctypes.byref(lvi))
    return buffer.value

def enumerate_listview_items(hwnd):
    """Enumerate items in a ListView control."""
    item_count = get_item_count(hwnd, LVM_GETITEMCOUNT, 0, 0)
    player_names = []

    if item_count == 0:
        return player_names

    print(f"Found {item_count} items in ListView.")

    for item_index in range(item_count):
        # Assume first column (0) is the player name
        player_name = get_listview_item_text(hwnd, item_index, 0)
        if player_name:
            player_names.append(player_name)
            print(f"Player {item_index + 1}: {player_name}")

    return player_names

def find_listview_in_panel(panel_hwnd):
    """Find the ListView control within a specific panel."""
    listview_hwnd = None

    def enum_child_proc(hwnd, lParam):
        nonlocal listview_hwnd
        class_name = win32gui.GetClassName(hwnd)
        if class_name == 'SysListView32':
            listview_hwnd = hwnd
            return False  # Stop enumeration once found
        return True

    win32gui.EnumChildWindows(panel_hwnd, enum_child_proc, None)
    return listview_hwnd

def main():
    print("FoxWQ ListView Data Extractor")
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

    # Find the CRoomPlayerListPanel
    panels = ['CRoomPlayerListPanel']
    def find_panel(panel_names):
        found_panels = []
        def enum_func(hwnd, param):
            try:
                class_name = win32gui.GetClassName(hwnd)
                window_text = win32gui.GetWindowText(hwnd)

                for panel_name in panel_names:
                    if panel_name.lower() in class_name.lower() or panel_name.lower() in window_text.lower():
                        found_panels.append(hwnd)

            except:
                pass
            return True

        win32gui.EnumChildWindows(main_window['hwnd'], enum_func, None)
        return found_panels

    found_panels = find_panel(panels)

    if not found_panels:
        print("No player list panels found.")
    else:
        print(f"Found {len(found_panels)} panels.")

        for panel_hwnd in found_panels:
            print(f"Analyzing panel HWND: {panel_hwnd}")

            listview_hwnd = find_listview_in_panel(panel_hwnd)

            if listview_hwnd:
                print(f"ListView control found within panel_HWND: {listview_hwnd}")
                player_names = enumerate_listview_items(listview_hwnd)

                if player_names:
                    print("\nExtracted player names:")
                    for player_name in player_names:
                        print(f"- {player_name}")
                else:
                    print("No player names extracted from ListView.")

if __name__ == "__main__":
    main()
