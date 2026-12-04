def wrap_text(text: str, width: int) -> list[str]:
    if width < 1:
        raise ValueError("width must be >= 1")

    words = text.split()
    if not words:
        return []

    lines: list[str] = []
    current_line = ""

    for word in words:
        if len(word) > width:
            # Finalize current line if non-empty
            if current_line:
                lines.append(current_line)
                current_line = ""

            # Hard-split into width-sized chunks
            chunks = [word[i:i + width] for i in range(0, len(word), width)]

            # All chunks except the last become their own lines
            for chunk in chunks[:-1]:
                lines.append(chunk)

            # The last chunk starts a new line that following words may join
            current_line = chunks[-1]
        else:
            if current_line:
                if len(current_line) + 1 + len(word) <= width:
                    current_line += " " + word
                else:
                    lines.append(current_line)
                    current_line = word
            else:
                current_line = word

    if current_line:
        lines.append(current_line)

    return lines
