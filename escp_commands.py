"""
ESC/P command library for Epson dot-matrix printers.
Provides helper functions to generate ESC/P commands for formatting.
"""

ESC = b"\x1b"
FF = b"\x0c"  # Form Feed


def esc_init():
    """Initialize printer (reset to defaults)."""
    return ESC + b"@"


def esc_set_10cpi():
    """Set character pitch to 10 CPI (condensed)."""
    return ESC + b"P"


def esc_set_12cpi():
    """Set character pitch to 12 CPI (standard)."""
    return ESC + b"M"


def esc_set_15cpi():
    """Set character pitch to 15 CPI (elite)."""
    return ESC + b"g"


def esc_bold(on: bool = True):
    """Enable or disable bold printing."""
    return ESC + b"E" if on else ESC + b"F"


def esc_underline(on: bool = True):
    """Enable or disable underline."""
    return ESC + b"-" + (b"\x01" if on else b"\x00")


def esc_line_spacing_6lpi():
    """Set line spacing to 6 LPI (1/6 inch per line)."""
    return ESC + b"2"


def esc_line_spacing_8lpi():
    """Set line spacing to 8 LPI (1/8 inch per line)."""
    return ESC + b"0" + b"\x18"  # ESC 0 + 24/216 inch


def esc_form_feed():
    """Eject current page."""
    return FF


def esc_carriage_return():
    """Carriage return."""
    return b"\r"


def esc_line_feed():
    """Line feed."""
    return b"\n"


def esc_crlf():
    """Carriage return + line feed."""
    return b"\r\n"


def to_bytes(s: str) -> bytes:
    """
    Convert string to bytes using CP437 encoding (common for dot-matrix).
    Falls back to replace errors with '?'.
    """
    return s.encode("cp437", errors="replace")


def build_printer_init(cpi: int = 10, lpi: int = 6) -> bytes:
    """
    Build initialization sequence for printer.
    
    Args:
        cpi: Character pitch (10, 12, or 15)
        lpi: Lines per inch (6 or 8)
    
    Returns:
        bytes: Complete initialization sequence
    """
    cmd = esc_init()
    cmd += esc_line_spacing_6lpi() if lpi == 6 else esc_line_spacing_8lpi()
    
    if cpi == 10:
        cmd += esc_set_10cpi()
    elif cpi == 12:
        cmd += esc_set_12cpi()
    elif cpi == 15:
        cmd += esc_set_15cpi()
    else:
        # Default to 10 CPI if invalid
        cmd += esc_set_10cpi()
    
    return cmd

