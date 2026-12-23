"""The differences between two texts, like `git diff`.

The idea: find the longest list of lines that both texts have in the same order.
Those did not change. What is only in the old text was removed, what is only in
the new one was added. We fill a table from the end: each box says how many
common lines are left from there.
"""


def diff(old, new):
    old, new = old.splitlines(), new.splitlines()
    common = [[0] * (len(new) + 1) for _ in range(len(old) + 1)]
    for i in reversed(range(len(old))):
        for j in reversed(range(len(new))):
            if old[i] == new[j]:
                common[i][j] = common[i + 1][j + 1] + 1
            else:
                common[i][j] = max(common[i + 1][j], common[i][j + 1])

    out, i, j = [], 0, 0
    while i < len(old) or j < len(new):
        if i < len(old) and j < len(new) and old[i] == new[j]:
            out.append("  " + old[i])
            i, j = i + 1, j + 1
        elif j == len(new) or (i < len(old) and common[i + 1][j] >= common[i][j + 1]):
            out.append("- " + old[i])
            i += 1
        else:
            out.append("+ " + new[j])
            j += 1
    return out


def patch(lines):
    """The new text, from the differences."""
    return "\n".join(line[2:] for line in lines if not line.startswith("- "))


if __name__ == "__main__":
    print("\n".join(diff("milk\neggs\nbread", "milk\nbutter\nbread\njam")))
