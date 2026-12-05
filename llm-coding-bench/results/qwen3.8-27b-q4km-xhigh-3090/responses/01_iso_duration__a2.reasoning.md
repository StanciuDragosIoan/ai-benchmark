We need answer user's request: Write Python module solution.py implementing parse_duration. Need output one Python code block containing complete file, nothing else. Need think through spec carefully.

We need parse ISO 8601 duration with specific rules.

Format: P[nY][nM][nW][nD][T[nH][nM][nS]]
- Units: Y=365 days, M before T=30 days, W=7 days, D=1 day, H=hour, M after T=minute, S=second.
- Components must appear exactly order, each at most once.
- Each number non-negative integer, except last component present may have decimal fraction: digits, then . or , then digits (e.g. 1.5, 0,25).
- Optional leading - negates whole duration.
- At least one component required. If T present, at least one time component H,M,S must follow.
- Letters uppercase only. No whitespace anywhere.
- Raise ValueError for invalid.

Need implement robust.

Need consider edge cases:
- Input type? signature s: str. Could be non-str? Probably raise ValueError? Could check isinstance(s, str) else ValueError.
- Empty string invalid.
- Leading '-' optional. If '-' then rest must valid. '-' alone invalid.
- Must start with 'P' after optional sign.
- No whitespace anywhere: regex or manual check.
- Components order exactly: date part optional? Format P[nY][nM][nW][nD][T...]. At least one component required. If T present, at least one time component. Does that allow P T? No, T present requires time component. Does it allow P1Y T? Yes. Does it allow P T1H? Yes? Format P[nY]...[T[nH]...], if T present at least one time component. So "PT1H" valid. "P1YT1H" valid. "P1Y" valid. "P" invalid. "PT" invalid.
- Each number non-negative integer except last component present may have decimal fraction. Need interpret "last component present" among all components? Yes. So only the final component in the duration can be fractional. E.g. "PT1H30.5M" valid? Last component M fractional, H integer. "PT1.5H30M" invalid because H not last but fractional. "P1.5Y" valid. "P1Y2.5M" valid? Last M fractional. "P1.5Y2M" invalid. "P1W2.5D" valid. "P1.5W2D" invalid. "PT1.5H30M" invalid. "PT1H30.5M" valid. "PT1H30M1.5S" valid. If only one component can be fractional.
- Decimal fraction: digits, then . or , then digits. Does it allow leading zeros? yes digits. Does it allow just "1."? no, then digits required. ".5"? no, digits before required. "1,5" valid. "1.5" valid. "1.5.6" invalid. "1,5,6" invalid.
- Non-negative integer: digits. Does it allow leading zeros? likely yes. "00" valid? digits. "00.5" valid? digits then . digits. Should be okay.
- Numbers can be large; Python int arbitrary. Convert to float for total seconds. Need be careful with decimal comma. Replace comma with dot for float? But if number huge, float may overflow? Return float. Could use Decimal for exact then float? Spec says returns total seconds float. We can parse to Decimal to avoid float intermediate? But final float. If huge, float('inf')? Python float conversion of huge Decimal may OverflowError? Actually float(Decimal('1e10000')) raises OverflowError? Let's check: float(Decimal('1e10000')) -> inf? I think Decimal to float may raise OverflowError? In Python, float(Decimal('1e10000')) returns inf? Need not worry. Could parse as float directly after replacing comma. But large int to float may OverflowError? float(10**400) raises OverflowError: int too large to convert to float. If we use Decimal, float(Decimal) maybe OverflowError? Actually Decimal can represent huge exponent, float conversion may return inf or raise? Let's recall: float(Decimal('1e99999999999999999999999999999999999999999999999999999999999999999999999999999999999999999999999999999