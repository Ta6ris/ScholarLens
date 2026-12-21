import re


def names(title):
    return {
        x.casefold()
        for x in re.findall(r"[\w-]+", title)
        if len(x) >= 3 and (sum(y.isupper() for y in x) >= 2 or re.search(r"\d", x))
    }
