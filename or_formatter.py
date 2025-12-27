"""
Official Receipt (AF51) formatter.
Builds the layout for OR forms with configurable offsets.
"""

from escp_commands import (
    build_printer_init,
    esc_bold,
    esc_crlf,
    to_bytes,
    esc_form_feed
)


def format_or_form(data: dict, dx: int = 0, dy: int = 0, cpi: int = 10) -> bytes:
    """
    Format an Official Receipt for printing.
    
    Args:
        data: Dictionary containing:
            - or_no: OR number (string)
            - date: Date (string)
            - payor: Payor name (string)
            - lines: List of dicts with 'desc' and 'amount'
        dx: Horizontal offset (number of spaces from left)
        dy: Vertical offset (number of blank lines at top)
        cpi: Character pitch (10, 12, or 15)
    
    Returns:
        bytes: Complete ESC/P formatted document ready for printing
    """
    lines = []
    
    # Apply vertical offset (blank lines at top)
    lines.extend([""] * dy)
    
    # Calculate line width based on CPI
    # At 10 CPI: ~70 chars, 12 CPI: ~85 chars, 15 CPI: ~100 chars
    if cpi == 10:
        line_width = 70
    elif cpi == 12:
        line_width = 85
    elif cpi == 15:
        line_width = 100
    else:
        line_width = 70  # Default
    
    # Horizontal offset prefix
    prefix = " " * dx
    
    # Header
    lines.append(prefix + " " * ((line_width - 18) // 2) + "OFFICIAL RECEIPT")
    lines.append("")
    
    # OR Number and Date
    or_no = data.get("or_no", "")
    date = data.get("date", "")
    or_line = f"OR No: {or_no}"
    date_line = f"Date: {date}"
    # Right-align date
    spacing = line_width - len(or_line) - len(date_line) - len(prefix)
    if spacing < 1:
        spacing = 1
    lines.append(prefix + or_line + " " * spacing + date_line)
    
    # Payor
    payor = data.get("payor", "")
    lines.append(prefix + f"Payor: {payor}")
    
    # Separator
    lines.append(prefix + "-" * line_width)
    
    # Column headers
    desc_header = "Description"
    amount_header = "Amount"
    desc_width = line_width - len(amount_header) - 5  # Reserve space for amount column
    header_line = desc_header.ljust(desc_width) + amount_header.rjust(len(amount_header) + 5)
    lines.append(prefix + header_line)
    
    # Another separator
    lines.append(prefix + "-" * line_width)
    
    # Line items
    total = 0.0
    items = data.get("lines", [])
    
    for item in items:
        desc = item.get("desc", "")
        amount = float(item.get("amount", 0))
        total += amount
        
        # Truncate description if too long
        if len(desc) > desc_width:
            desc = desc[:desc_width - 3] + "..."
        
        amount_str = f"{amount:,.2f}"
        item_line = desc.ljust(desc_width) + amount_str.rjust(len(amount_header) + 5)
        lines.append(prefix + item_line)
    
    # Total separator
    lines.append(prefix + "-" * line_width)
    
    # Total line (will be bold in final output)
    total_str = f"{total:,.2f}"
    total_line = "TOTAL".ljust(desc_width) + total_str.rjust(len(amount_header) + 5)
    lines.append(prefix + total_line)
    
    # Blank lines
    lines.append("")
    lines.append("")
    
    # Signature area
    sig_text = "Collecting Officer: __________________"
    sig_spacing = (line_width - len(sig_text)) // 2
    if sig_spacing < 0:
        sig_spacing = 0
    lines.append(prefix + " " * sig_spacing + sig_text)
    
    # Add trailing blank lines
    lines.append("")
    lines.append("")
    
    # Build complete print job
    # Initialize printer
    payload = build_printer_init(cpi=cpi, lpi=6)
    
    # Add content (make TOTAL bold)
    for i, line in enumerate(lines):
        if "TOTAL" in line and total_str in line:
            # Make total line bold
            payload += esc_bold(True)
            payload += to_bytes(line)
            payload += esc_bold(False)
            payload += esc_crlf()
        else:
            payload += to_bytes(line)
            payload += esc_crlf()
    
    # Form feed to eject
    payload += esc_form_feed()
    
    return payload


def format_calibration_page(dx: int = 0, dy: int = 0, cpi: int = 10) -> bytes:
    """
    Format a calibration test page with rulers and markers.
    
    Args:
        dx: Horizontal offset
        dy: Vertical offset
        cpi: Character pitch
    
    Returns:
        bytes: Calibration page ready for printing
    """
    lines = []
    
    # Apply offsets
    lines.extend([""] * dy)
    prefix = " " * dx
    
    # Calculate line width
    if cpi == 10:
        line_width = 70
    elif cpi == 12:
        line_width = 85
    elif cpi == 15:
        line_width = 100
    else:
        line_width = 70
    
    # Title
    title = "CALIBRATION TEST PAGE"
    lines.append(prefix + " " * ((line_width - len(title)) // 2) + title)
    lines.append("")
    
    # Instructions
    lines.append(prefix + "Current settings:")
    lines.append(prefix + f"  Horizontal offset (dx): {dx} spaces")
    lines.append(prefix + f"  Vertical offset (dy): {dy} lines")
    lines.append(prefix + f"  Character pitch (CPI): {cpi}")
    lines.append("")
    
    # Horizontal ruler (every 10 characters)
    ruler = "0"
    for i in range(1, line_width):
        if i % 10 == 0:
            ruler += str(i // 10)
        elif i % 5 == 0:
            ruler += "+"
        else:
            ruler += "-"
    lines.append(prefix + ruler)
    lines.append("")
    
    # Vertical markers (every 5 lines)
    for i in range(20):
        marker = "|" if i % 5 == 0 else " "
        line_num = str(i).rjust(3) if i % 5 == 0 else "   "
        lines.append(prefix + line_num + marker + " " * (line_width - 4))
    
    lines.append("")
    lines.append(prefix + "-" * line_width)
    lines.append("")
    
    # Simulated OR fields
    lines.append(prefix + " " * ((line_width - 18) // 2) + "OFFICIAL RECEIPT")
    lines.append("")
    lines.append(prefix + "OR No: [1234567]" + " " * (line_width - 30) + "Date: [2025-01-15]")
    lines.append(prefix + "Payor: [SAMPLE PAYOR NAME]")
    lines.append(prefix + "-" * line_width)
    lines.append(prefix + "Description".ljust(50) + "Amount".rjust(20))
    lines.append(prefix + "-" * line_width)
    lines.append(prefix + "Sample item 1".ljust(50) + "1,000.00".rjust(20))
    lines.append(prefix + "Sample item 2".ljust(50) + "2,500.00".rjust(20))
    lines.append(prefix + "-" * line_width)
    lines.append(prefix + "TOTAL".ljust(50) + "3,500.00".rjust(20))
    lines.append("")
    lines.append(prefix + " " * ((line_width - 35) // 2) + "Collecting Officer: __________________")
    
    # Build print job
    payload = build_printer_init(cpi=cpi, lpi=6)
    
    # Convert lines to bytes
    for line in lines:
        payload += to_bytes(line)
        payload += esc_crlf()
    
    payload += esc_form_feed()
    
    return payload

