import seed_data


def merge_sorted(a, b, key=lambda x: x):
    """
    Merge two sorted lists into one sorted list.
    Uses two pointers. Does not use sort() or sorted().
    """
    result = []

    i = 0
    j = 0

    while i < len(a) and j < len(b):
        if key(a[i]) <= key(b[j]):
            result.append(a[i])
            i += 1
        else:
            result.append(b[j])
            j += 1

    while i < len(a):
        result.append(a[i])
        i += 1

    while j < len(b):
        result.append(b[j])
        j += 1

    return result



def second_highest_fare(fares):
    """
    Return the second-highest distinct fare.
    Uses one pass through the list.
    """
    highest = None
    second_highest = None

    for fare in fares:
        if highest is None or fare > highest:
            second_highest = highest
            highest = fare

        elif fare != highest and (
            second_highest is None or fare > second_highest
        ):
            second_highest = fare

    return second_highest


def duplicate_bookings(bookings):
    """
    Find passenger-trip pairs that appear more than once.
    Return duplicate pairs in sorted order.
    """
    counts = {}

    for booking in bookings:
        key = (booking["passenger_id"], booking["trip_id"])

        counts[key] = counts.get(key, 0) + 1

    duplicates = []

    for key, count in counts.items():
        if count > 1:
            duplicates.append(key)

    return sorted(duplicates)


def pairs_for_budget_nested(fares, budget):
    """
    Find all pairs of indices whose fares add up to budget.
    Uses nested loops.
    Returns matching pairs and comparison count.
    """
    pairs = []
    comparisons = 0

    for i in range(len(fares)):
        for j in range(i + 1, len(fares)):
            comparisons += 1

            if fares[i] + fares[j] == budget:
                pairs.append((i, j))

    return pairs, comparisons



def pairs_for_budget_hashed(fares, budget):
    """
    Find all pairs of indices whose fares add up to budget.
    Uses a dictionary for efficient lookup.
    Returns matching pairs and lookup count.
    """
    seen = {}
    pairs = []
    lookups = 0

    for i, fare in enumerate(fares):
        complement = budget - fare

        lookups += 1

        if complement in seen:
            for previous_index in seen[complement]:
                pairs.append((previous_index, i))

        if fare not in seen:
            seen[fare] = []

        seen[fare].append(i)

    pairs.sort(key=lambda pair: (pair[0], pair[1]))

    return pairs, lookups


def cosine_similarity(a, b):
    if len(a) != len(b):
        raise ValueError("Vectors must have the same length")

    dot_product = sum(x * y for x, y in zip(a, b))

    magnitude_a = sum(x * x for x in a) ** 0.5
    magnitude_b = sum(y * y for y in b) ** 0.5

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)