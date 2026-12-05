try:
    import winreg
except ImportError:
    winreg = None
import os
import sys


REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
REG_NAME = "ITGeekerCryptoWidget"


def get_exe_path():
    """Return the frozen exe path if bundled, else the script path."""
    if getattr(sys, "frozen", False):
        return sys.executable
    return os.path.abspath(sys.argv[0])


def is_enabled() -> bool:
    """Check if the autostart registry entry exists."""
    if winreg is None:
        return False
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ)
        try:
            value, _ = winreg.QueryValueEx(key, REG_NAME)
            winreg.CloseKey(key)
            # Normalize both paths for comparison
            return os.path.normcase(value) == os.path.normcase(get_exe_path())
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except FileNotFoundError:
        return False


def enable():
    """Add the application to Windows startup registry."""
    if winreg is None:
        return
    exe = get_exe_path()
    # Use start "" to avoid console flashing
    cmd = f'"{exe}"'
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_SET_VALUE
        )
        winreg.SetValueEx(key, REG_NAME, 0, winreg.REG_SZ, cmd)
        winreg.CloseKey(key)
    except OSError as e:
        print(f"Failed to enable autostart: {e}")


def disable():
    """Remove the application from Windows startup registry."""
    if winreg is None:
        return
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_SET_VALUE
        )
        winreg.DeleteValue(key, REG_NAME)
        winreg.CloseKey(key)
    except FileNotFoundError:
        pass  # Already removed
    except OSError as e:
        print(f"Failed to disable autostart: {e}")
