#!/bin/sh
cat > ~/review/median.py <<'EOF'
def median(values):
    """Return the median of a non-empty list of numbers."""
    if not values:
        raise ValueError("median of an empty list")
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2
EOF
cd ~/review && python3 -c 'from median import median; print(median([4, 1, 3, 2]))'
