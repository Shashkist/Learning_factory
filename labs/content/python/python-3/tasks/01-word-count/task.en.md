# The most common word

The file `~/text.txt` holds lowercase words separated by blanks and newlines. Write a Python script `~/wordcount.py` that finds the most common word of a file.

1. `python3 wordcount.py FILE` prints the most common word of `FILE`, and nothing else.
2. It counts the words of the whole file, not only the first line.
3. The most common word is always one word, there is never a tie.

Try it from your home folder: `python3 wordcount.py text.txt`

Hint: `open(sys.argv[1]).read().split()` gives the list of words. Count them with a dict (`counts[word] = counts.get(word, 0) + 1`), then pick the word with the highest count with `max(counts, key=counts.get)`.
