def wrap_text(text, width):
    if width < 1:
        raise ValueError("width")
    lines, cur = [], ""
    for w in text.split():
        if len(w) > width:
            if cur:
                lines.append(cur)
            chunks = [w[i:i + width] for i in range(0, len(w), width)]
            lines.extend(chunks[:-1])
            cur = chunks[-1]
            continue
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines
