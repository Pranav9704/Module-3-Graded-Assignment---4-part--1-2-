"""
Two small address translators: one for paging, one for segmentation.
Bad addresses (a missing page, or an offset past a segment's limit)
are reported as faults, not exceptions.
"""

PAGE_SIZE = 1024
PAGE_TABLE = {0: 5, 1: 2, 2: 9, 3: 1}
SEGMENT_TABLE = {0: (1000, 400), 1: (2200, 300), 2: (500, 150)}  # {segment: (base, limit)}


def translate_paged(logical_address):
    page_number = logical_address // PAGE_SIZE
    offset = logical_address % PAGE_SIZE
    if page_number not in PAGE_TABLE:
        return None, f"page fault (page {page_number} not in page table)"
    frame = PAGE_TABLE[page_number]
    physical_address = frame * PAGE_SIZE + offset
    return physical_address, f"page {page_number}, offset {offset}, frame {frame}"


def translate_segmented(segment, offset):
    if segment not in SEGMENT_TABLE:
        return None, f"segmentation fault (segment {segment} not in segment table)"
    base, limit = SEGMENT_TABLE[segment]
    if offset >= limit:
        return None, f"segmentation fault (offset {offset} >= limit {limit})"
    return base + offset, f"segment {segment}, base {base}, limit {limit}"


if __name__ == "__main__":
    print("--- Paged addresses ---")
    for addr in (260, 1500, 3000, 5000):
        physical, note = translate_paged(addr)
        if physical is None:
            print(f"logical {addr:>5} -> FAULT: {note}")
        else:
            print(f"logical {addr:>5} -> physical {physical:>6}  ({note})")

    print("\n--- Segmented addresses ---")
    for segment, offset in ((0, 150), (1, 350), (2, 100)):
        physical, note = translate_segmented(segment, offset)
        if physical is None:
            print(f"(seg {segment}, offset {offset}) -> FAULT: {note}")
        else:
            print(f"(seg {segment}, offset {offset}) -> physical {physical:>6}  ({note})")
