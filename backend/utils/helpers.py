def reconstruct_abstract(index):
    if not index:
        return None

    words = []

    for word, positions in index.items():
        for pos in positions:
            while len(words) <= pos:
                words.append(None)
            words[pos] = word

    return " ".join(w for w in words if w)
