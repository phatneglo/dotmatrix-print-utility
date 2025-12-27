"""
Official Receipt (AF51) formatter.
Builds the layout for OR forms with configurable offsets.
Only prints the variable data (blue fields) - form text is pre-printed.
"""

from escp_commands import (
    build_printer_init,
    esc_bold,
    esc_crlf,
    to_bytes,
    esc_form_feed
)


def number_to_words(amount: float) -> str:
    """
    Convert a number to words in English (Filipino format).
    Example: 16275.40 -> "Sixteen Thousand Two Hundred Seventy-Five Pesos and Forty Cents Only"
    """
    ones = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]
    teens = ["Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", 
             "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
    
    pesos = int(amount)
    cents = int(round((amount - pesos) * 100))
    
    def convert_hundreds(n):
        if n == 0:
            return ""
        result = ""
        if n >= 100:
            result += ones[n // 100] + " Hundred"
            if n % 100 != 0:
                result += " "
        n = n % 100
        if n >= 20:
            result += tens[n // 10]
            if n % 10 != 0:
                result += "-" + ones[n % 10]
        elif n >= 10:
            result += teens[n - 10]
        elif n > 0:
            result += ones[n]
        return result
    
    if pesos == 0 and cents == 0:
        return "Zero Pesos Only"
    
    words = ""
    if pesos >= 1000000:
        millions = pesos // 1000000
        words += convert_hundreds(millions) + " Million"
        pesos = pesos % 1000000
        if pesos > 0:
            words += " "
    
    if pesos >= 1000:
        thousands = pesos // 1000
        words += convert_hundreds(thousands) + " Thousand"
        pesos = pesos % 1000
        if pesos > 0:
            words += " "
    
    if pesos > 0:
        words += convert_hundreds(pesos)
    
    if pesos == 1:
        words += " Peso"
    else:
        words += " Pesos"
    
    if cents > 0:
        if pesos > 0:
            words += " and "
        cents_words = convert_hundreds(cents)
        words += cents_words
        if cents == 1:
            words += " Cent"
        else:
            words += " Cents"
    
    words += " Only"
    return words


def format_or_form(data: dict, dx: int = 0, dy: int = 0, cpi: int = 10) -> bytes:
    """
    Format an Official Receipt for printing.
    Only prints variable data (blue fields) - form text is pre-printed.
    
    Args:
        data: Dictionary containing:
            - or_no: OR number (string, e.g., "CAL 2932875")
            - date: Date (string, e.g., "November 14, 2025")
            - payor_no: Payor number (string, optional)
            - mop: Mode of Payment (string, optional, e.g., "ANNUAL")
            - payor: Payor name (string)
            - period_covered: Period covered (string, optional, e.g., "4 Otr 2025")
            - lines: List of dicts with 'desc' and 'amount'
            - collecting_officer: Name of collecting officer (string, optional)
            - payment_method: "Cash", "Check", "Treasury Warrant", or "Money Order" (optional)
            - payment_ref: Reference number for check/warrant (string, optional)
            - payment_date: Date of check/warrant (string, optional)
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
    
    # ===== DATE AND RECEIPT NUMBER (top right area) =====
    # Position: Date on left, OR number on right
    date = data.get("date", "")
    or_no = data.get("or_no", "")
    or_formatted = f"Nº {or_no}" if or_no else ""
    
    # Calculate spacing for date and OR number
    date_line = f"Date: {date}"
    spacing = line_width - len(date_line) - len(or_formatted)
    if spacing < 3:
        spacing = 3
    lines.append(prefix + date_line + " " * spacing + or_formatted)
    lines.append("")  # Space for barcode area
    
    # ===== PAYOR INFORMATION SECTION =====
    # Payor No
    payor_no = data.get("payor_no", "")
    if payor_no:
        lines.append(prefix + f"Payor No: {payor_no}")
    
    # Mode of Payment and Period Covered (on same line)
    mop = data.get("mop", "")
    period = data.get("period_covered", "")
    if mop or period:
        mop_line = f"MOP: {mop}" if mop else ""
        period_line = f"Period Covered: {period}" if period else ""
        if mop_line and period_line:
            spacing = line_width - len(mop_line) - len(period_line)
            if spacing < 3:
                spacing = 3
            lines.append(prefix + mop_line + " " * spacing + period_line)
        elif mop_line:
            lines.append(prefix + mop_line)
        elif period_line:
            lines.append(prefix + period_line)
    
    # Payor Name (shown twice as in the form)
    payor = data.get("payor", "")
    if payor:
        lines.append(prefix + f"Payor Name: {payor}")
        lines.append(prefix + payor)
    
    lines.append("")
    
    # ===== LINE ITEMS SECTION =====
    # Only print the data, not the column headers (they're pre-printed)
    total = 0.0
    items = data.get("lines", [])
    
    # Calculate description width (leave space for amount column on right)
    desc_width = line_width - 15  # Reserve 15 chars for amount column
    
    for item in items:
        desc = item.get("desc", "")
        amount = float(item.get("amount", 0))
        total += amount
        
        # Truncate description if too long
        if len(desc) > desc_width:
            desc = desc[:desc_width - 3] + "..."
        
        amount_str = f"{amount:,.2f}"
        item_line = desc.ljust(desc_width) + amount_str.rjust(15)
        lines.append(prefix + item_line)
    
    lines.append("")
    
    # ===== TOTAL AMOUNT (in box on right) =====
    total_str = f"{total:,.2f}"
    total_box_width = 20
    total_box = "+" + "-" * (total_box_width - 2) + "+"
    total_line1 = "|" + "TOTAL".center(total_box_width - 2) + "|"
    total_line2 = "|" + total_str.rjust(total_box_width - 2) + "|"
    total_box_end = "+" + "-" * (total_box_width - 2) + "+"
    
    # Position total box on right
    total_spacing = line_width - total_box_width
    lines.append(prefix + " " * total_spacing + total_box)
    lines.append(prefix + " " * total_spacing + total_line1)
    lines.append(prefix + " " * total_spacing + total_line2)
    lines.append(prefix + " " * total_spacing + total_box_end)
    lines.append("")
    
    # ===== AMOUNT IN WORDS =====
    amount_words = number_to_words(total)
    # Wrap if too long
    if len(amount_words) > line_width - 18:
        words_parts = amount_words.split(" and ")
        if len(words_parts) > 1 and len(words_parts[0]) < line_width - 18:
            lines.append(prefix + "Amount in Words: " + words_parts[0] + " and")
            lines.append(prefix + " " * 18 + words_parts[1])
        else:
            lines.append(prefix + "Amount in Words: " + amount_words[:line_width - 18])
    else:
        lines.append(prefix + "Amount in Words: " + amount_words)
    lines.append("")
    
    # ===== PAYMENT METHOD CHECKBOXES =====
    # Only mark the selected payment method (checkboxes are pre-printed)
    payment_method = data.get("payment_method", "").upper()
    payment_ref = data.get("payment_ref", "")
    payment_date = data.get("payment_date", "")
    
    # Print marked checkbox line
    checkbox_line = prefix + "  [ ] Cash  [ ] Treasury Warrant  [ ] Check  [ ] Money Order"
    if payment_method:
        if "CASH" in payment_method:
            checkbox_line = checkbox_line.replace("[ ] Cash", "[X] Cash")
        elif "TREASURY" in payment_method or "WARRANT" in payment_method:
            checkbox_line = checkbox_line.replace("[ ] Treasury Warrant", "[X] Treasury Warrant")
        elif "CHECK" in payment_method:
            checkbox_line = checkbox_line.replace("[ ] Check", "[X] Check")
        elif "MONEY" in payment_method or "ORDER" in payment_method:
            checkbox_line = checkbox_line.replace("[ ] Money Order", "[X] Money Order")
    lines.append(checkbox_line)
    
    # Payment reference and date (if provided)
    if payment_ref:
        lines.append(prefix + f"Treasury Warrant, Check, Money Order Number: {payment_ref}")
    if payment_date:
        lines.append(prefix + f"Date of Treasury Warrant, Check, Money Order: {payment_date}")
    
    lines.append("")
    lines.append("")
    
    # ===== COLLECTING OFFICER SIGNATURE =====
    # Signature line
    sig_line = prefix + "_" * 40
    lines.append(sig_line)
    
    # Officer name (centered)
    officer_name = data.get("collecting_officer", "")
    if officer_name:
        name_line = prefix + officer_name.upper()
        name_spacing = (line_width - len(name_line)) // 2
        if name_spacing < 0:
            name_spacing = 0
        lines.append(prefix + " " * name_spacing + name_line)
    
    lines.append("")
    lines.append("")
    
    # Build complete print job
    payload = build_printer_init(cpi=cpi, lpi=6)
    
    # Add content (make TOTAL box bold)
    for line in lines:
        # Make TOTAL box bold
        if "TOTAL" in line and "|" in line:
            payload += esc_bold(True)
            payload += to_bytes(line)
            payload += esc_bold(False)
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
    
    # Simulated OR data fields (only variable data, not pre-printed text)
    lines.append(prefix + "Date: November 14, 2025" + " " * (line_width - 35) + "Nº CAL 2932875")
    lines.append("")
    lines.append(prefix + "Payor No: 25-M1027-00002")
    lines.append(prefix + "MOP: ANNUAL" + " " * (line_width - 25) + "Period Covered: 4 Otr 2025")
    lines.append(prefix + "Payor Name: HIGH6 CORP.")
    lines.append(prefix + "HIGH6 CORP.")
    lines.append("")
    lines.append(prefix + "Business tax".ljust(55) + "6,000.00".rjust(15))
    lines.append(prefix + "Mayors permit fee (bplo)".ljust(55) + "2,036.00".rjust(15))
    lines.append("")
    total_box = "+" + "-" * 18 + "+"
    total_line1 = "|" + "TOTAL".center(18) + "|"
    total_line2 = "|" + "16,275.40".rjust(18) + "|"
    total_box_end = "+" + "-" * 18 + "+"
    total_spacing = line_width - 20
    lines.append(prefix + " " * total_spacing + total_box)
    lines.append(prefix + " " * total_spacing + total_line1)
    lines.append(prefix + " " * total_spacing + total_line2)
    lines.append(prefix + " " * total_spacing + total_box_end)
    lines.append("")
    lines.append(prefix + "Amount in Words: Sixteen Thousand Two Hundred Seventy-Five Pesos and Forty Cents Only")
    lines.append("")
    lines.append(prefix + "  [X] Cash  [ ] Treasury Warrant  [ ] Check  [ ] Money Order")
    lines.append("")
    lines.append(prefix + "_" * 40)
    lines.append(prefix + " " * ((line_width - 11) // 2) + "JULIET CRUZ")
    
    # Build print job
    payload = build_printer_init(cpi=cpi, lpi=6)
    
    # Convert lines to bytes
    for line in lines:
        payload += to_bytes(line)
        payload += esc_crlf()
    
    payload += esc_form_feed()
    
    return payload
